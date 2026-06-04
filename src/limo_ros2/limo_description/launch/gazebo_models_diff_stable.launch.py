import os

from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    package_name = 'limo_description'
    robot_name_in_model = 'limo_diff'

    pkg_share = get_package_share_directory(package_name)

    default_urdf_model_path = os.path.join(
        pkg_share,
        'urdf',
        'limo_four_diff.xacro'
    )

    default_rviz_config_path = os.path.join(
        pkg_share,
        'rviz',
        'urdf.rviz'
    )

    default_world_path = os.path.join(
        pkg_share,
        'worlds',
        'empty_with_state.world'
    )

    use_sim_time = LaunchConfiguration('use_sim_time')
    use_rviz = LaunchConfiguration('use_rviz')
    gui = LaunchConfiguration('gui')
    world = LaunchConfiguration('world')
    urdf_model = LaunchConfiguration('urdf_model')
    rviz_config_file = LaunchConfiguration('rviz_config_file')

    declare_use_sim_time = DeclareLaunchArgument(
        'use_sim_time',
        default_value='true'
    )

    declare_use_rviz = DeclareLaunchArgument(
        'use_rviz',
        default_value='false'   # 默认关 RViz，训练时不需要
    )

    declare_gui = DeclareLaunchArgument(
        'gui',
        default_value='false'   # 默认 headless（gzserver only），训练快 ~30%
                                # 想看仿真时加参数：gui:=true use_rviz:=true
    )

    declare_world = DeclareLaunchArgument(
        'world',
        default_value=default_world_path
    )

    declare_urdf_model = DeclareLaunchArgument(
        'urdf_model',
        default_value=default_urdf_model_path
    )

    declare_rviz_config_file = DeclareLaunchArgument(
        'rviz_config_file',
        default_value=default_rviz_config_path
    )

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[
            {
                'robot_description': Command(['xacro ', urdf_model]),
                'use_sim_time': use_sim_time
            }
        ],
        output='screen'
    )

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('gazebo_ros'),
                'launch',
                'gazebo.launch.py'
            )
        ),
        launch_arguments={
            'world': world,
            'gui': gui,
            'verbose': 'false'
        }.items()
    )

    spawn_entity = TimerAction(
        period=10.0,
        actions=[
            Node(
                package='gazebo_ros',
                executable='spawn_entity.py',
                arguments=[
                    '-entity', robot_name_in_model,
                    '-topic', 'robot_description',
                    '-x', '0.0',
                    '-y', '0.0',
                    '-z', '0.2',
                    '-Y', '0.0',
                    '-timeout', '120'
                ],
                output='screen'
            )
        ]
    )

    rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        condition=IfCondition(use_rviz),
        parameters=[
            {
                'use_sim_time': use_sim_time
            }
        ],
        arguments=['-d', rviz_config_file],
        output='screen'
    )

    return LaunchDescription([
        declare_use_sim_time,
        declare_use_rviz,
        declare_gui,
        declare_world,
        declare_urdf_model,
        declare_rviz_config_file,
        robot_state_publisher,
        gazebo,
        spawn_entity,
        rviz
    ])
