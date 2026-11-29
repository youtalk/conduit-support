#!/usr/bin/env bats

# WSL: detection, address choice and the Windows setup, with a fake Windows
# PowerShell. GitHub's runners have no WSL 2, so this is what CI covers.

load helpers

setup() {
  load_script
  make_fixture
  STUBS="$BATS_TEST_TMPDIR/stubs"
  mkdir -p "$STUBS"
  PATH="$STUBS:$PATH"
  export PATH
  PAIR_FORCE_VIA=""
  PAIR_TTY="$BATS_TEST_TMPDIR/tty"
  : > "$PAIR_TTY"
  export PAIR_TTY
  echo 'Linux version 6.6.87.2-microsoft-standard-WSL2 (root@build)' > "$CONDUIT_PAIR_ROOT/proc/version"
  stub_powershell
  stub_ip "$WSL_ROUTE" "$WSL_ADDRS"
}

WSL_ROUTE='1.1.1.1 via 172.28.0.1 dev eth0 src 172.28.1.2 uid 1000'
WSL_ADDRS='1: lo    inet 127.0.0.1/8 scope host lo
2: eth0    inet 172.28.1.2/20 brd 172.28.15.255 scope global eth0'

# stub_powershell: a fake powershell.exe (PAIR_POWERSHELL). It decodes the
# -EncodedCommand it gets into $PS_STUB/calls and answers from $PS_STUB:
#   addrs       Get-NetIPConfiguration: "kind<TAB>alias<TAB>ip" lines
#   nat         portproxy / firewall probe (NAT): "PP ..." and "FW ..." lines
#   hv          Hyper-V firewall probe (mirrored): "ALLOW", "FW ..." and "DONE"
#   nat_after   when present, the elevated run (Start-Process) applies it as
#   hv_after    the new nat / hv; when absent, the prompt counts as declined
stub_powershell() {
  export PS_STUB="$BATS_TEST_TMPDIR/ps"
  mkdir -p "$PS_STUB"
  : > "$PS_STUB/addrs"
  : > "$PS_STUB/nat"
  : > "$PS_STUB/hv"
  cat > "$STUBS/powershell.exe" << 'STUB'
#!/usr/bin/env bash
d="$PS_STUB"
for a; do last="$a"; done
script="$(printf '%s' "$last" | base64 -d | iconv -f UTF-16LE -t UTF-8)"
printf '%s\n---\n' "$script" >> "$d/calls"
case "$script" in
  *Start-Process*)
    [ ! -e "$d/nat_after" ] || mv "$d/nat_after" "$d/nat"
    [ ! -e "$d/hv_after" ] || mv "$d/hv_after" "$d/hv"
    ;;
  *Get-NetIPConfiguration*) sed 's/$/\r/' "$d/addrs" ;;
  *"portproxy show"*) sed 's/$/\r/' "$d/nat" ;;
  *Get-NetFirewallHyperVVMSetting*) sed 's/$/\r/' "$d/hv" ;;
esac
STUB
  chmod +x "$STUBS/powershell.exe"
  export PAIR_POWERSHELL="$STUBS/powershell.exe"
}

# stub_wslinfo MODE: fake `wslinfo --networking-mode`.
stub_wslinfo() {
  printf '#!/usr/bin/env bash\nprintf "%s\\r\\n"\n' "$1" > "$STUBS/wslinfo"
  chmod +x "$STUBS/wslinfo"
}

# --- detection ------------------------------------------------------------------

@test "WSL 1: /proc/version without the WSL 2 kernel" {
  echo 'Linux version 4.4.0-22621-Microsoft (Microsoft@Microsoft.com)' > "$CONDUIT_PAIR_ROOT/proc/version"
  check_wsl
  [ "$PAIR_WSL" = wsl1 ]
}

@test "WSL 2 without wslinfo is NAT" {
  check_wsl
  [ "$PAIR_WSL" = nat ]
}

@test "WSL 2 networking mode comes from wslinfo" {
  stub_wslinfo mirrored
  check_wsl
  [ "$PAIR_WSL" = mirrored ]
}

@test "WSL 2 with an unknown wslinfo answer is NAT" {
  stub_wslinfo virtioproxy
  check_wsl
  [ "$PAIR_WSL" = nat ]
}

@test "not WSL" {
  echo 'Linux version 6.8.0 (buildd@ubuntu)' > "$CONDUIT_PAIR_ROOT/proc/version"
  check_wsl
  [ -z "$PAIR_WSL" ]
}

@test "NAT lets Zenoh through" {
  export RMW_IMPLEMENTATION=rmw_zenoh_cpp
  PAIR_WSL_NETWORKING=nat check_environment
  [ "$PAIR_WSL" = nat ]
}

@test "NAT stops Fast DDS too" {
  PAIR_WSL_NETWORKING=nat run check_environment
  [ "$status" -eq 1 ]
  has "NAT networking"
  has "rmw_zenoh_cpp"
}

@test "mirrored lets DDS through" {
  export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
  PAIR_WSL_NETWORKING=mirrored check_environment
  [ "$PAIR_WSL" = mirrored ]
}

# --- addresses ------------------------------------------------------------------

@test "NAT: Windows' adapters, link-local dropped, spaces in names replaced" {
  printf 'lan\tWi-Fi\t192.168.1.20\nlan\tEthernet 2\t10.0.0.5\nlan\tEthernet 3\t169.254.10.1\nts\tTailscale\t100.101.1.2\n' > "$PS_STUB/addrs"
  run wsl_windows_addresses
  [ "$status" -eq 0 ]
  [ "$output" = $'lan Wi-Fi 192.168.1.20\nlan Ethernet_2 10.0.0.5\nts Tailscale 100.101.1.2' ]
}

@test "NAT: the address query keeps LAN adapters without a gateway and leaves out vEthernet" {
  run wsl_windows_addresses
  grep -q 'elseif ($_.InterfaceAlias -notlike "vEthernet\*") { "lan" }' "$PS_STUB/calls"
}

@test "NAT: the LAN choices are Windows' and the Tailscale one is Windows' too" {
  PAIR_WSL=nat
  PAIR_WIN_ADDRS=$'lan Wi-Fi 192.168.1.20\nlan Ethernet 10.0.0.5\nts Tailscale 100.101.1.2'
  run lan_candidates
  [ "$output" = $'Wi-Fi 192.168.1.20\nEthernet 10.0.0.5' ]
  run tailscale_address
  [ "$output" = 100.101.1.2 ]
}

@test "NAT: no Windows address stops with the fixes" {
  PAIR_WSL=nat
  run pick_address
  [ "$status" -eq 1 ]
  has "could not be read from WSL"
  has "networkingMode=mirrored"
}

@test "NAT: pick_address offers Windows' address" {
  PAIR_WSL=nat
  printf 'lan\tWi-Fi\t192.168.1.20\n' > "$PS_STUB/addrs"
  pick_address
  [ "$PAIR_HOST" = 192.168.1.20 ]
  [ "$PAIR_VIA" = lan ]
}

@test "mirrored: Windows' Tailscale address is not a LAN choice but the Tailscale one" {
  PAIR_WSL=mirrored
  stub_ip '1.1.1.1 via 192.168.1.1 dev eth0 src 192.168.1.20 uid 1000' \
    '1: lo    inet 127.0.0.1/8 scope host lo
2: eth0    inet 192.168.1.20/24 brd 192.168.1.255 scope global eth0
3: eth1    inet 100.101.1.2/32 scope global eth1'
  run lan_candidates
  [ "$output" = "eth0 192.168.1.20" ]
  run tailscale_address
  [ "$output" = 100.101.1.2 ]
}

# --- DDS ports ------------------------------------------------------------------

@test "DDS ports: 250 from 7400 + 250 x domain" {
  PAIR_DOMAIN=0
  [ "$(dds_ports)" = "7400 7649" ]
  PAIR_DOMAIN=123
  [ "$(dds_ports)" = "38150 38399" ]
}

@test "DDS ports stop at 65535 for the highest domains" {
  PAIR_DOMAIN=232
  [ "$(dds_ports)" = "65400 65535" ]
}

@test "Fast DDS unique-flow ports: 7000-7399 for any domain" {
  PAIR_DOMAIN=0
  [ "$(fastdds_flow_ports)" = "7000 7399" ]
  PAIR_DOMAIN=123
  [ "$(fastdds_flow_ports)" = "7000 7399" ]
}

# --- Windows setup: NAT ---------------------------------------------------------

@test "NAT: nothing to do when the ports are forwarded to this WSL and allowed" {
  PAIR_WSL=nat
  printf 'PP Address Port Address Port\nPP 0.0.0.0 7449 172.28.1.2 7449\nPP 0.0.0.0 7447 172.28.1.2 7447\n' > "$PS_STUB/nat"
  run wsl_open_ports TCP:7449 TCP:7447
  [ "$status" -eq 0 ]
  [ -z "$output" ]
}

@test "NAT: a forward to an old WSL address is set up again" {
  PAIR_WSL=nat
  printf 'PP 0.0.0.0 7449 172.28.1.2 7449\nPP 0.0.0.0 7447 172.20.9.9 7447\n' > "$PS_STUB/nat"
  echo n > "$PAIR_TTY"
  wsl_open_ports TCP:7449 TCP:7447 > "$BATS_TEST_TMPDIR/out"
  output="$(cat "$BATS_TEST_TMPDIR/out")"
  has "connectport=7447 connectaddress=172.28.1.2"
  lacks "listenport=7449"
  has "-Profile Private,Domain"
  has "Remove-NetFirewallRule -Name 'Conduit-WSL-*'"
  has "the iPhone cannot connect until then"
  [[ "$PAIR_WSL_FIX" == *"listenport=7447"* ]]
}

@test "NAT: a missing firewall rule is set up again" {
  PAIR_WSL=nat
  printf 'PP 0.0.0.0 7447 172.28.1.2 7447\nFW TCP:7447\n' > "$PS_STUB/nat"
  echo n > "$PAIR_TTY"
  run wsl_open_ports TCP:7447
  has "New-NetFirewallRule -Name Conduit-WSL-TCP-7447"
}

@test "NAT: a declined prompt leaves the fix for the causes" {
  PAIR_WSL=nat
  PAIR_DOMAIN=0
  PAIR_RMW=zenoh
  echo y > "$PAIR_TTY"
  wsl_open_ports TCP:7449 TCP:7447 > "$BATS_TEST_TMPDIR/out"
  output="$(cat "$BATS_TEST_TMPDIR/out")"
  has "Windows was not set up"
  grep -q Start-Process "$PS_STUB/calls"
  [[ "$PAIR_WSL_FIX" == *"listenport=7449"* ]]
  run wsl_causes
  has "Windows does not let Conduit's ports in to WSL yet"
  has "listenport=7447"
  has "WSL's address changes"
}

@test "NAT: an approved prompt is checked again" {
  PAIR_WSL=nat
  printf 'PP 0.0.0.0 7449 172.28.1.2 7449\nPP 0.0.0.0 7447 172.28.1.2 7447\n' > "$PS_STUB/nat_after"
  echo y > "$PAIR_TTY"
  wsl_open_ports TCP:7449 TCP:7447 > "$BATS_TEST_TMPDIR/out"
  output="$(cat "$BATS_TEST_TMPDIR/out")"
  has "Windows is set up for Conduit."
  [ -z "$PAIR_WSL_FIX" ]
}

@test "WSL 1 and native Linux leave Windows alone" {
  PAIR_WSL=wsl1
  run wsl_open_ports TCP:7449
  [ -z "$output" ]
  PAIR_WSL=""
  run wsl_open_ports TCP:7449
  [ -z "$output" ]
  [ ! -e "$PS_STUB/calls" ]
}

@test "no Windows PowerShell: says what Windows needs" {
  PAIR_WSL=nat
  rm "$STUBS/powershell.exe"
  unset PAIR_POWERSHELL
  run wsl_open_ports TCP:7449 TCP:7447
  [ "$status" -eq 0 ]
  has "Windows PowerShell cannot be run from WSL"
  has "TCP ports 7449 7447 to this WSL (172.28.1.2)"
}

# --- Windows setup: mirrored ----------------------------------------------------

@test "mirrored: nothing to do when the Hyper-V firewall lets everything in" {
  PAIR_WSL=mirrored
  printf 'ALLOW\nFW TCP:7449\nDONE\n' > "$PS_STUB/hv"
  run wsl_open_ports TCP:7449 UDP:7400-7649
  [ -z "$output" ]
}

@test "mirrored: nothing to do when the rules are there" {
  PAIR_WSL=mirrored
  printf 'DONE\n' > "$PS_STUB/hv"
  run wsl_open_ports TCP:7449 UDP:7400-7649
  [ -z "$output" ]
}

@test "mirrored: a missing rule is added for Private and Domain networks" {
  PAIR_WSL=mirrored
  printf 'FW UDP:7400-7649\nDONE\n' > "$PS_STUB/hv"
  echo n > "$PAIR_TTY"
  run wsl_open_ports TCP:7449 UDP:7400-7649
  has "port(s) 7400-7649/udp"
  has "New-NetFirewallHyperVRule -Name Conduit-WSL-UDP-7400-7649"
  has "-Profiles Private,Domain"
  lacks "Conduit-WSL-TCP-7449"
  has "Remove-NetFirewallHyperVRule -Name 'Conduit-WSL-*'"
}

@test "mirrored: a probe that did not finish counts every port as missing" {
  PAIR_WSL=mirrored
  echo n > "$PAIR_TTY"
  run wsl_open_ports TCP:7449 UDP:7400-7649
  has "Conduit-WSL-TCP-7449"
  has "Conduit-WSL-UDP-7400-7649"
}

@test "mirrored: a probe that fails after the prompt is not taken for success" {
  PAIR_WSL=mirrored
  printf 'FW TCP:7449\nDONE\n' > "$PS_STUB/hv"
  : > "$PS_STUB/hv_after"
  echo y > "$PAIR_TTY"
  wsl_open_ports TCP:7449 > "$BATS_TEST_TMPDIR/out"
  output="$(cat "$BATS_TEST_TMPDIR/out")"
  lacks "Windows is set up for Conduit."
  has "Windows was not set up"
  [[ "$PAIR_WSL_FIX" == *"Conduit-WSL-TCP-7449"* ]]
}

# --- mirrored after NAT ----------------------------------------------------------

@test "mirrored: a portproxy left by NAT is found and removed" {
  PAIR_WSL=mirrored
  printf 'PP Address Port Address Port\nPP 0.0.0.0 7449 172.28.1.2 7449\nPP 0.0.0.0 7447 172.28.1.2 7447\nPP 0.0.0.0 8080 172.28.1.2 8080\n' > "$PS_STUB/nat"
  printf 'PP 0.0.0.0 8080 172.28.1.2 8080\n' > "$PS_STUB/nat_after"
  echo y > "$PAIR_TTY"
  run wsl_clear_portproxies 7449 7447
  [ "$status" -eq 0 ]
  has "port(s) 7449 7447 to WSL's old NAT address"
  has "netsh interface portproxy delete v4tov4 listenport=7449 listenaddress=0.0.0.0"
  has "netsh interface portproxy delete v4tov4 listenport=7447 listenaddress=0.0.0.0"
  lacks "listenport=8080"
  has "Removed."
}

@test "mirrored: a portproxy that stays stops the script" {
  PAIR_WSL=mirrored
  printf 'PP 0.0.0.0 7447 172.28.1.2 7447\n' > "$PS_STUB/nat"
  echo n > "$PAIR_TTY"
  run wsl_clear_portproxies 7449 7447
  [ "$status" -eq 1 ]
  has "listenport=7447"
  has "Remove them and run this script again."
}

@test "mirrored: no portproxy, nothing to do" {
  PAIR_WSL=mirrored
  run wsl_clear_portproxies 7449 7447
  [ "$status" -eq 0 ]
  [ -z "$output" ]
}

@test "NAT keeps its portproxies" {
  PAIR_WSL=nat
  printf 'PP 0.0.0.0 7447 172.28.1.2 7447\n' > "$PS_STUB/nat"
  run wsl_clear_portproxies 7449 7447
  [ "$status" -eq 0 ]
  [ -z "$output" ]
  [ ! -e "$PS_STUB/calls" ]
}

# --- connections that hang -------------------------------------------------------

@test "the Zenoh router check gives up on a connection that hangs" {
  # Like the real one, the connect is the background process itself.
  tcp_open() { exec sleep 30; }
  local start=$SECONDS
  run zenoh_router_listening 7447
  [ "$status" -ne 0 ]
  ((SECONDS - start < 10))
}

@test "wait_for_data skips the ros2 daemon where the CLI can" {
  cat > "$STUBS/ros2" << STUB
#!/usr/bin/env bash
echo "\$*" >> "$BATS_TEST_TMPDIR/ros2.log"
case "\$*" in
  "topic echo --help") echo "  --no-daemon           Do not spawn nor use an already running daemon" ;;
  "topic echo"*) echo "    frame_id: conduit_base_link" ;;
esac
STUB
  chmod +x "$STUBS/ros2"
  run wait_for_data 5
  [ "$status" -eq 0 ]
  grep -q -- '^topic echo --no-daemon --qos-durability transient_local' "$BATS_TEST_TMPDIR/ros2.log"
}

@test "wait_for_data keeps the daemon where the CLI has no --no-daemon" {
  cat > "$STUBS/ros2" << STUB
#!/usr/bin/env bash
echo "\$*" >> "$BATS_TEST_TMPDIR/ros2.log"
case "\$*" in
  "topic echo --help") echo "  --qos-durability" ;;
  "topic echo"*) echo "    frame_id: conduit_base_link" ;;
esac
STUB
  chmod +x "$STUBS/ros2"
  run wait_for_data 5
  [ "$status" -eq 0 ]
  grep -q -- '^topic echo --qos-durability transient_local' "$BATS_TEST_TMPDIR/ros2.log"
}
