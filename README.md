# Fast-LIO SLAM 与 Nav2 导航集成项目

本项目是一个基于 ROS 2 的完整机器人自主导航解决方案，集成了 `FAST_LIO_ROS2` 进行实时激光雷达惯性里程计与建图（SLAM），`pcd2pgm` 工具将点云地图转换为导航所需的2D栅格地图，并最终使用 `Nav2` 框架实现路径规划和自主导航。

## 项目结构

```
ws_Fast_LIO/
├── src/                      # ROS 2 功能包源码
│   ├── FAST_LIO_ROS2/        # FAST-LIO SLAM 核心功能包
│   ├── pcd2pgm/              # 将 .pcd 点云地图转换为 .pgm 栅格地图的工具包
│   └── nav/                  # Nav2 导航配置文件和启动文件
├── build/                    # 编译生成文件的中间目录
├── install/                  # 编译安装后的目标文件目录
└── log/                      # colcon 构建日志
```

### 重要文件解析

-   **`src/FAST_LIO_ROS2/launch/mapping.launch.py`**:
    -   **作用**: 启动 FAST-LIO 的 SLAM 过程。它会运行 `lidas_slam` 节点，处理激光雷达和 IMU 数据，实时生成点云地图，并发布 `tf` 变换。

-   **`src/pcd2pgm/config/pcd2pgm.yaml`**:
    -   **作用**: `pcd2pgm` 节点的配置文件。
    -   `pcd_file`: **指定输入的 `.pcd` 点云地图的绝对路径**。这是从 SLAM 步骤保存下来的地图。

-   **`src/pcd2pgm/launch/pcd2pgm_launch.py`**:
    -   **作用**: 启动地图转换节点。该节点会读取 `pcd2pgm.yaml` 中指定的 `.pcd` 文件，将其处理后发布为 `/map` 话题（`nav_msgs/msg/OccupancyGrid` 类型）。

-   **`src/nav/maps/`**:
    -   **作用**: 存放用于导航的 `.pgm` 和 `.yaml` 地图文件。`map_saver` 保存的地图建议存放在此。

-   **`src/nav/config/nav2_params.yaml`**:
    -   **作用**: Nav2 导航框架的核心参数文件。定义了定位、全局规划、局部规划、行为树等所有导航相关模块的参数。

-   **`src/nav/launch/navigation_launch.py`**:
    -   **作用**: 启动 Nav2 导航系统的总入口。它会加载 `nav2_params.yaml` 参数文件和指定的地图，并启动 Nav2 的所有必要节点。

## 端到端使用流程

以下是从零开始进行 SLAM 建图，到最终实现自主导航的完整步骤。

### 准备工作：编译工作空间

在开始之前，请确保已编译整个工作空间。

```bash
# 回到工作空间根目录
cd /home/c/ws_Fast_LIO

# 编译所有功能包
colcon build

# 设置环境变量
source install/setup.bash
```

### 步骤 1: 使用 FAST-LIO 进行 SLAM 建图

此步骤的目的是操作机器人（或播放数据包）在环境中移动，并生成一张点云地图。

1.  **启动 SLAM 节点**
    在一个新的终端中，运行 `mapping.launch.py` 来启动 FAST-LIO。
    ```bash
    ros2 launch fast_lio mapping.launch.py
    ```

2.  **运行机器人或数据**
    -   **真实机器人**: 启动您的机器人激光雷达和 IMU 驱动。
    -   **数据集 (rosbag)**: 在另一个终端中播放您的 rosbag 文件。
        ```bash
        ros2 bag play <your_bag_file.db3>
        ```

3.  **保存点云地图**
    当您对地图感到满意时，使用 `fast_lio` 提供的服务来保存地图。
    在执行
    ```bash
    ros2 launch fast_lio mapping.launch.py
    ```
    的终端执行ctrl+C，地图即可以时间戳的命名形式自动保存到` /home/c/fast_lio_maps` 目录
    **注意**: 请确保 `/home/c/fast_lio_maps` 目录存在，或者使用您选择的其他路径。

### 步骤 2: 将 PCD 地图转换为 PGM 栅格地图

导航系统（Nav2）使用的是2D栅格地图 (`.pgm`) 而不是点云地图 (`.pcd`)。此步骤将完成格式转换。

1.  **修改 `pcd2pgm` 配置文件**
    打开 `src/pcd2pgm/config/pcd2pgm.yaml` 文件，将 `pcd_file` 参数修改为您在**步骤 1**中保存的 `.pcd` 文件的绝对路径。
    ```yaml
    # src/pcd2pgm/config/pcd2pgm.yaml
    pcd2pgm:
      ros__parameters:
        pcd_file: /home/c/fast_lio_maps/my_slam_map.pcd # <-- 修改这里
        # ... 其他参数
    ```

2.  **启动 `pcd2pgm` 节点**
    在一个终端中，运行 `pcd2pgm_launch.py`。它会加载 `.pcd` 文件并将其作为 `/map` 话题发布。
    ```bash
    ros2 launch pcd2pgm pcd2pgm_launch.py
    ```

3.  **使用 `map_saver` 保存地图**
    打开**另一个**终端，使用 `nav2_map_server` 中的 `map_saver_cli` 工具来订阅 `/map` 话题并将其保存为文件。
    ```bash
    # 切换到你希望保存地图的目录，例如 nav 包的 maps 文件夹
    cd /home/c/ws_Fast_LIO/src/nav/maps

    # 使用 map_saver 保存地图，-f 参数指定文件名
    ros2 run nav2_map_server map_saver_cli -t /map -f my_final_map
    ```
    执行后，`src/nav/maps/` 目录下会生成 `my_final_map.pgm` 和 `my_final_map.yaml` 两个文件。

### 步骤 3: 使用 Nav2 进行自主导航

现在我们有了导航所需的地图，可以启动 Nav2 进行路径规划了。

1.  **确认导航启动文件中的地图路径**
    检查 `src/nav/launch/navigation_launch.py` 文件，确保 `map` 参数指向您在**步骤 2**中生成的 `.yaml` 地图文件。
    ```python
    # src/nav/launch/navigation_launch.py
    # ...
    map_yaml_file = os.path.join(my_nav_dir, 'maps', 'my_final_map.yaml') # <-- 确认文件名正确
    # ...
    ```

2.  **启动 Nav2 导航系统**
    在一个终端中，运行导航启动文件。
    ```bash
    ros2 launch nav navigation_launch.py
    ```
    该命令会自动启动 Nav2 的所有组件以及 RViz。

3.  **在 RViz 中进行交互**
    -   **初始化定位**: 在 RViz 中，使用 "2D Pose Estimate" 工具在地图上标记机器人的初始位置和朝向。AMCL 将根据此初始姿态进行定位。
    -   **设置导航目标**: 使用 "Nav2 Goal" 工具在地图上点击一个目标点，Nav2 将自动规划路径并控制机器人前往该点。

通过以上三个步骤，您就完成了从 SLAM 建图到最终实现自主导航的全过程。
