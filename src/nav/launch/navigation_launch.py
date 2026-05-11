import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

def generate_launch_description():
    # 1. 获取各个功能包的安装路径
    nav2_bringup_dir = get_package_share_directory('nav2_bringup')
    my_nav_dir = get_package_share_directory('nav')

    # 2. 指定你的地图和参数文件路径
    # 注意：确保这里的文件名和你在 maps/config 文件夹下的一致
    map_yaml_file = os.path.join(my_nav_dir, 'maps', 'my_final_map.yaml')
    params_file = os.path.join(my_nav_dir, 'config', 'nav2_params.yaml')

    # 3. 定义导航主启动文件
    # 我们直接包含官方的 bringup_launch.py，它是 Nav2 的总入口
    nav_bringup_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(nav2_bringup_dir, 'launch', 'bringup_launch.py')),
        launch_arguments={
            'map': map_yaml_file,               # 静态地图
            'use_sim_time': 'false',            # 真实机器人设为 false
            'params_file': params_file,         # 你的参数
            'autostart': 'true',                # 自动进入 Active 状态
            'use_rviz': 'true'                  # 是否自动启动 RViz
        }.items()
    )

    return LaunchDescription([
        nav_bringup_launch
    ])