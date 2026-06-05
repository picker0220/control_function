#!/usr/bin/env python3
from setuptools import setup, find_packages

setup(
    name='control_function',
    version='1.0.0',
    packages=find_packages(where='src'),
    package_dir={'': 'src'},
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/control_function']),
        ('share/control_function', ['package.xml']),
        ('share/control_function/launch', ['launch/control_function_launch.py']),
    ],
    install_requires=['setuptools'],
    author='VibeCoding Team',
    description='UAV intelligent control package',
    license='MIT',
    entry_points={
        'console_scripts': [
            'health_check_node = health_check.health_check_node:main',
            'sensor_sync_node = sensor_fusion.sensor_sync_node:main',
            'flight_control_node = flight_control.flight_control_node:main',
            'gimbal_controller_node = gimbal_control.gimbal_controller_node:main',
            'lights_control_node = lights_control.lights_control_node:main',
            'semi_autonomous_patrol_node = semi_autonomous.semi_autonomous_patrol_node:main',
        ],
    },
)
