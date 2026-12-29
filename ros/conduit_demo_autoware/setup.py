from glob import glob

from setuptools import find_packages, setup

package_name = 'conduit_demo_autoware'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.xml')),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Yutaka Kondo',
    maintainer_email='yutaka.kondo@youtalk.jp',
    description='The Conduit Autoware demo: Autoware Core driving a simulated car among road users',
    license='Apache-2.0',
    extras_require={'test': ['pytest']},
    entry_points={
        'console_scripts': [
            'sample_map = conduit_demo_autoware.sample_map:main',
            'check_conflicts = conduit_demo_autoware.check_conflicts:main',
            'start = conduit_demo_autoware.start:main',
            'road_users = conduit_demo_autoware.road_users:main',
        ],
    },
)
