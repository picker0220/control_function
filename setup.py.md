# control_function Python包配�?(setup.py)

## 文件说明

Python包的setuptools配置文件，定义了包的元数据、入口点和数据文件。是ROS2 ament_python构建系统的核心配置文件�?

## 配置详解

### 包信�?

```python
name = 'control_function'
version = '1.0.0'
```

### 数据文件

```python
data_files = [
    ('share/ament_index/resource_index/packages', ['resource/' + 'control_function']),
    ('share/control_function/launch', ['launch/control_function_launch.py']),
]
```

| 路径 | 内容 | 说明 |
|------|------|------|
| `share/ament_index/resource_index/packages` | `resource/control_function` | 资源索引文件 |
| `share/control_function/launch` | `launch/control_function_launch.py` | 启动文件 |

### 入口�?(console_scripts)

每个入口点定义了一个可执行的命令行工具�?

```python
entry_points = {
    'console_scripts': [
        'health_check_node = control_function.src.health_check.health_check_node:main',
        'sensor_sync_node = control_function.src.sensor_fusion.sensor_sync_node:main',
        'flight_control_node = control_function.src.flight_control.flight_control_node:main',
        'gimbal_controller_node = control_function.src.gimbal_control.gimbal_controller_node:main',
        'lights_control_node = control_function.src.lights_control.lights_control_node:main',
        'semi_autonomous_patrol_node = control_function.src.semi_autonomous.semi_autonomous_patrol_node:main',
    ],
}
```

## 运行命令对照�?

| 命令 | 对应节点 | 说明 |
|------|---------|------|
| `ros2 run control_function health_check_node` | HealthCheckNode | 健康检�?|
| `ros2 run control_function sensor_sync_node` | SensorSyncNode | 传感器融�?|
| `ros2 run control_function flight_control_node` | FlightControlNode | 飞行控制 |
| `ros2 run control_function gimbal_controller_node` | GimbalControllerNode | 云台控制 |
| `ros2 run control_function lights_control_node` | LightControllerNode | 灯光控制 |
| `ros2 run control_function semi_autonomous_patrol_node` | SemiAutonomousPatrolNode | 半自动巡检 |

## 构建流程

```bash
# 1. 进入工作空间
cd ~/fastlio_ws

# 2. 构建control_function�?
colcon build --packages-select control_function

# 3. 加载环境
source install/setup.bash

# 4. 运行节点
ros2 run control_function health_check_node
```

## 目录结构

构建后生成的目录结构�?

```
install/control_function/
├── lib/
�?  └── control_function/
�?      ├── health_check_node          # 健康检查可执行文件
�?      ├── sensor_sync_node           # 传感器融合可执行文件
�?      ├── flight_control_node        # 飞行控制可执行文�?
�?      ├── gimbal_controller_node     # 云台控制可执行文�?
�?      ├── lights_control_node        # 灯光控制可执行文�?
�?      └── semi_autonomous_patrol_node # 半自动巡检可执行文�?
└── share/
    └── control_function/
        └── launch/
            └── control_function_launch.py  # 启动文件
```

## 注意事项

- 入口点的模块路径相对�?`src/` 目录
- 每个节点�?`main()` 函数是程序入�?
- data_files 确保启动文件被正确安�?
- 修改setup.py后需要重新构建包

