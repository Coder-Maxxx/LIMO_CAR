# LIMO 仿真训练环境安装说明

> 本文档用于在一台**全新的 Windows 电脑**上，从零搭建出与参照机器**完全一致**的
> LIMO 小车 Gazebo 仿真 + 强化学习训练环境，并打通「仿真 → 训练」流程。
>
> 完成本文档后，你将得到：
> 1. 可运行的 **Gazebo Classic 11** 仿真环境；
> 2. 能在 Gazebo 里加载 **LIMO 小车模型**并在训练场景（world）中运行；
> 3. 与参照机器一致的 **ROS2 Humble + Python + PyTorch(GPU)** 训练环境。

---

## 0. 总体说明（请先读）

**为什么要用 WSL2？**
ROS2 + Gazebo Classic 在原生 Windows 上几乎无法正常工作。业界通行、也是参照机器采用的方案是：
**在 Windows 里通过 WSL2 运行 Ubuntu 22.04，所有 ROS2 / Gazebo / 训练都在这个 Ubuntu 里进行。**
Gazebo、RViz 的图形窗口会通过 WSLg 直接显示在 Windows 桌面上，体验和原生 Linux 基本一致。

**目标版本清单（务必对齐）**

| 组件 | 版本 | 安装方式 |
| --- | --- | --- |
| 操作系统底座 | Windows 10/11 + **WSL2** | Windows 功能 |
| Linux 发行版 | **Ubuntu 22.04 LTS** | Microsoft Store / wsl 命令 |
| GPU 驱动 | Windows 端 **NVIDIA 驱动**（支持 WSL CUDA） | NVIDIA 官网 |
| 机器人中间件 | **ROS2 Humble**（desktop） | apt 官方源 |
| 仿真器 | **Gazebo Classic 11.10.2** | apt |
| ROS-Gazebo 桥接 | **ros-humble-gazebo-ros-pkgs 3.9.0** | apt |
| Python | **3.10**（venv，带 system-site-packages） | python3-venv |
| 深度学习 | **PyTorch 2.12.0+cu126**（仅 torch） | pip（官方 CUDA 源） |
| 科学计算等 | numpy/scipy/pandas/matplotlib/tensorboard/transforms3d 等 | pip |

> ⚠️ **前提**：参照机器有 NVIDIA 显卡，本文档默认你的电脑也有 NVIDIA 显卡，
> 因此 PyTorch 装 GPU 版。若你的电脑**没有 NVIDIA 显卡**，请先告知文档作者，
> 改用 CPU 版 PyTorch（安装命令不同）。

---

## 1. 启用 WSL2 并安装 Ubuntu 22.04

### 1.1 启用 WSL（管理员 PowerShell）

右键开始菜单 →「**终端（管理员）**」或「Windows PowerShell（管理员）」，执行：

```powershell
wsl --install -d Ubuntu-22.04
```

这条命令会自动：启用 WSL 功能、安装 WSL2 内核、安装 Ubuntu 22.04。
**安装完成后请重启电脑。**

> 如果系统提示已存在 WSL 但版本是 1，请执行 `wsl --set-default-version 2`。
> 如果 `wsl --install` 报错或机器较旧，可先单独执行：
> ```powershell
> wsl --update
> wsl --set-default-version 2
> wsl --install -d Ubuntu-22.04
> ```

### 1.2 首次进入 Ubuntu，创建用户

重启后，从开始菜单打开「**Ubuntu 22.04**」。首次启动会要求你设置
**用户名**和**密码**（这个密码后面 `sudo` 要用，请记牢）。

### 1.3 确认版本正确

在 Ubuntu 终端里执行：

```bash
lsb_release -a
```

应显示 `Ubuntu 22.04`（Codename: jammy）。在 PowerShell 里执行 `wsl -l -v`
应看到 Ubuntu-22.04 的 `VERSION` 为 **2**。

### 1.4 更新系统软件源

```bash
sudo apt update && sudo apt upgrade -y
```

---

## 2. 安装 NVIDIA 驱动 + 打通 WSL GPU

> WSL2 的 GPU 加速**不需要在 Ubuntu 里装显卡驱动**，只需在 **Windows 端**装好支持 WSL 的 NVIDIA 驱动即可，CUDA 能力会自动透传进 WSL。

### 2.1 在 Windows 安装 NVIDIA 驱动

1. 打开 <https://www.nvidia.com/Download/index.aspx>，选你的显卡型号，下载并安装**最新 Game Ready / Studio 驱动**（近两年的驱动均自带 WSL 支持）。
2. 安装完**重启电脑**。

> 注意：**不要**在 WSL 的 Ubuntu 里 `apt install nvidia-driver-xxx`，那是给原生 Linux 用的，会和 WSL 冲突。

### 2.2 在 WSL 里验证 GPU 可见

打开 Ubuntu 终端：

```bash
nvidia-smi
```

应能看到你的显卡、驱动版本和 `CUDA Version`。**看到显卡信息即说明 GPU 已透传成功**（PyTorch 的 GPU 验证留到第 6 步）。

---

## 3. 安装 ROS2 Humble

以下命令均在 **Ubuntu 终端**执行。

### 3.1 设置语言环境（locale）

```bash
sudo apt update && sudo apt install -y locales
sudo locale-gen en_US en_US.UTF-8
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
export LANG=en_US.UTF-8
```

### 3.2 添加 ROS2 软件源

```bash
sudo apt install -y software-properties-common curl
sudo add-apt-repository universe -y

sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
  -o /usr/share/keyrings/ros-archive-keyring.gpg

echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" \
  | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null
```

### 3.3 安装 ROS2 Humble

```bash
sudo apt update
sudo apt install -y ros-humble-desktop
sudo apt install -y ros-dev-tools
```

> `ros-humble-desktop` 已包含 RViz2、demo 例子等，体积较大，下载需要一些时间。

### 3.4 让 ROS2 环境每次自动加载

```bash
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
source ~/.bashrc
```

### 3.5 验证 ROS2（官方 talker / listener）

开**两个** Ubuntu 终端：

终端 A：
```bash
ros2 run demo_nodes_cpp talker
```
终端 B：
```bash
ros2 run demo_nodes_py listener
```

A 不断发布消息、B 不断收到 `I heard: ...`，即 ROS2 安装成功（Ctrl+C 退出）。

---

## 4. 安装 Gazebo Classic 11 + LIMO 仿真所需 ROS 包

> 本项目使用 **Gazebo Classic 11**（命令是 `gazebo` / `gzserver` / `gzclient`），
> **不是**新版 Ignition / gz-sim，请勿混淆。

### 4.1 安装 Gazebo Classic 11

```bash
sudo apt update
sudo apt install -y gazebo libgazebo-dev
```

验证版本（应为 **11.x**，参照机器为 11.10.2）：

```bash
gazebo --version
```

### 4.2 安装 ROS2 ↔ Gazebo 桥接及 LIMO 配套包

```bash
sudo apt install -y \
  ros-humble-gazebo-ros-pkgs \
  ros-humble-gazebo-ros \
  ros-humble-gazebo-plugins \
  ros-humble-gazebo-msgs \
  ros-humble-xacro \
  ros-humble-robot-state-publisher \
  ros-humble-joint-state-publisher \
  ros-humble-joint-state-publisher-gui \
  ros-humble-rviz2 \
  ros-humble-rqt-robot-steering \
  ros-humble-teleop-twist-keyboard
```

> 这些是 LIMO 仿真包 `limo_car` / `limo_description` 声明的依赖，必须装齐。

### 4.3 验证 Gazebo 图形界面能弹出（WSLg）

```bash
gazebo
```

应弹出一个 Gazebo 空世界窗口（**显示在 Windows 桌面上**）。能看到窗口即说明
Gazebo + WSLg 图形显示正常。关闭窗口继续。

> 若窗口**全白 / 黑屏**，见文末「常见问题」第 1 条。

---

## 5. 获取 LIMO 仿真包（车模型 + 训练场景）

LIMO 小车的模型、传感器、Ackermann 控制以及所有训练场景（world）都在
GitHub 仓库里。**先建好工作区目录，再 clone。**

### 5.1 创建 colcon 工作区并拉取代码

```bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src

# 拉取仓库（仓库里是 src/limo_ros2 结构）
git clone https://github.com/Coder-Maxxx/LIMO_CAR.git

# 把仓库内的 limo_ros2 仿真包放到工作区 src 下
cp -r LIMO_CAR/src/limo_ros2 ~/ros2_ws/src/
```

> 说明：
> - 仓库 `LIMO_CAR` 的根是一个 `ros2_ws` 结构，仿真包位于 `src/limo_ros2`。
> - 上面用 `cp` 把 `limo_ros2` 摊平到你自己的 `~/ros2_ws/src/` 下，方便 colcon 构建。
> - 仓库中 `.bak` / `.save` 等调试备份文件可直接忽略，不影响使用。
> - 本仓库当前**仅包含仿真包 `limo_ros2`**；强化学习训练代码（`limo_safe_rl` 等）
>   将另行提供。

### 5.2 构建工作区

```bash
cd ~/ros2_ws
colcon build --symlink-install
```

构建完成后，设置自动加载工作区环境：

```bash
echo "source ~/ros2_ws/install/setup.bash" >> ~/.bashrc
source ~/.bashrc
```

### 5.3 验证：在 Gazebo 里加载 LIMO 小车

```bash
ros2 launch limo_car ackermann_gazebo.launch.py
```

应弹出 Gazebo 并看到 **LIMO 小车模型**出现在世界里。看到小车即说明仿真包就绪。

> 不同版本 launch 文件名可能略有差异，可用 `ls ~/ros2_ws/src/limo_ros2/limo_car/launch/`
> 查看可用的 launch 文件。

---

## 6. 安装 Python 训练环境（venv + PyTorch GPU + 关键包）

> 训练代码运行在一个独立的 Python 虚拟环境（venv）里，且需要能访问系统 ROS2 的
> Python 包，因此创建 venv 时要加 `--system-site-packages`。

### 6.1 安装 venv 工具并创建虚拟环境

```bash
sudo apt install -y python3-venv python3-pip
cd ~/ros2_ws
python3 -m venv --system-site-packages .venv
```

确认 Python 版本为 3.10：

```bash
.venv/bin/python --version    # 应显示 Python 3.10.x
```

### 6.2 激活 venv 并升级 pip

```bash
source ~/ros2_ws/.venv/bin/activate
python -m pip install --upgrade pip
```

> 激活后命令行前面会出现 `(.venv)`。

### 6.3 安装 PyTorch（GPU / CUDA 12.6 版）

⚠️ **这一步是重点，版本和源都不能错**：

```bash
pip install torch==2.12.0 --index-url https://download.pytorch.org/whl/cu126
```

> 本项目只用 torch，**不需要** torchvision / torchaudio。

### 6.4 安装其余关键包

把随本文档一起提供的 `requirements.txt` 放到 `~/ros2_ws/` 下，然后：

```bash
cd ~/ros2_ws
pip install -r requirements.txt
```

> `requirements.txt` 里也列了 torch 版本作记录，但 torch 已在 6.3 装好，这里会自动跳过。
> 若你不想用 requirements.txt，也可手动安装关键包：
> ```bash
> pip install numpy==2.2.6 scipy==1.8.0 pandas==2.3.3 matplotlib==3.10.9 \
>             tensorboard==2.20.0 transforms3d==0.3.1 PyYAML==5.4.1
> ```

### 6.5 验证 PyTorch 能用 GPU

```bash
python -c "import torch; print('torch', torch.__version__); print('cuda available:', torch.cuda.is_available()); print('device:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU only')"
```

期望输出类似：

```
torch 2.12.0+cu126
cuda available: True
device: NVIDIA GeForce RTX ...
```

**`cuda available: True` 即表示 PyTorch 成功用上了 GPU。**

---

## 7. 环境验证总览 & 运行训练

### 7.1 环境是否装成功——逐项自检

| 检查项 | 命令 | 期望结果 |
| --- | --- | --- |
| Ubuntu 版本 | `lsb_release -a` | Ubuntu 22.04 |
| GPU 透传 | `nvidia-smi` | 显示显卡信息 |
| ROS2 | talker/listener（见 3.5） | listener 收到消息 |
| Gazebo 版本 | `gazebo --version` | 11.x |
| Gazebo 图形 | `gazebo` | 弹出空世界窗口 |
| LIMO 仿真 | `ros2 launch limo_car ackermann_gazebo.launch.py` | Gazebo 里出现小车 |
| PyTorch GPU | 见 6.5 | `cuda available: True` |

以上全部通过，即环境与参照机器一致、可用于训练。

### 7.2 运行强化学习训练（收到训练代码后）

> 本仓库当前只含仿真包。强化学习训练代码（如 `limo_safe_rl`）会另行提供。
> 收到训练代码后，操作流程如下（占位说明，实际以训练代码自带 README 为准）：

```bash
# 1) 把训练代码放进工作区 src
#    （例如把 limo_safe_rl 整个文件夹复制到 ~/ros2_ws/src/）

# 2) 如训练包是 ament 包，需要重新构建工作区
cd ~/ros2_ws
colcon build --symlink-install
source ~/ros2_ws/install/setup.bash

# 3) 每次跑训练前，固定先加载 ROS2 + 激活 venv
source /opt/ros/humble/setup.bash
source ~/ros2_ws/.venv/bin/activate

# 4) 用 venv 的 python 运行训练脚本（具体脚本名以训练代码为准）
#    例如：
#    python ~/ros2_ws/src/limo_safe_rl/limo_safe_rl/train.py
```

> 关键约定（与参照机器一致）：**跑训练前必须先 `source /opt/ros/humble/setup.bash`，
> 再激活 `.venv`，并用 `.venv` 里的 python 执行脚本。**

---

## 8. 常见问题（来自实际踩坑经验）

**1. Gazebo / RViz 窗口全白或黑屏（WSLg 显示异常）**
现象：图形界面能弹出但内容全白，俗称 "COPY MODE"。
解决：在 **Windows PowerShell** 里执行 `wsl --shutdown`，等几秒后重新打开 Ubuntu 即可恢复。

**2. `colcon build` 报找不到某个 ROS 包**
多半是第 4.2 节的依赖没装齐。回到 4.2 把命令完整再跑一遍。

**3. `nvidia-smi` 在 WSL 里报 command not found / 无输出**
说明 Windows 端 NVIDIA 驱动未装好或太旧。回到第 2 节，去 NVIDIA 官网装最新驱动并重启电脑。

**4. PyTorch `cuda available: False`**
- 确认 `nvidia-smi` 在 WSL 里有输出；
- 确认 torch 装的是 `+cu126` 版本（`pip show torch` 看版本号），而不是 CPU 版；
- 若装错成 CPU 版，先 `pip uninstall torch`，再用 6.3 的命令重装。

**5. 每次新开终端要不要手动 source？**
若已按 3.4、5.2 把 `source ... setup.bash` 写进 `~/.bashrc`，则 ROS2 和工作区会自动加载。
但 **venv 需要每次手动 `source ~/ros2_ws/.venv/bin/activate`**（或在训练脚本里指定 venv 的 python）。

---

## 附：与参照机器的精确版本对照

| 组件 | 参照机器版本 |
| --- | --- |
| Ubuntu | 22.04.5 LTS (jammy) |
| ROS2 | Humble |
| Gazebo | Classic 11.10.2 |
| gazebo-ros-pkgs | 3.9.0 |
| Python | 3.10.12 |
| PyTorch | 2.12.0+cu126 |
| numpy / scipy / pandas | 2.2.6 / 1.8.0 / 2.3.3 |
| matplotlib / tensorboard | 3.10.9 / 2.20.0 |
| transforms3d / PyYAML | 0.3.1 / 5.4.1 |
