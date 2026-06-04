
# 安装运行环境

1. 在 Anaconda 中创建新环境并激活

``` bash
conda create --name app39 python=3.9
conda activate app39
```

2. 依次安装运行环境的依赖包

``` bash
pip install pyradiomics
pip install PyQt6
pip install pyinstaller
pip install "numpy<2"
pip install paramiko
pip install scp
pip install scipy
pip install kimimaro
pip install crackle-codec 
pip install qdarkstyle
```

3. 修改库文件
由于 kimimaro 中的代码缺陷，少部分代码并未适应高版本的 numpy，需要修改环境中的 `intake.py` 文件
该库文件在作者电脑中的位置位于：`C:\ProgramData\anaconda3\envs\app39\lib\site-packages\kimimaro\intake.py`
请将其替换为：`resources\intake_overwrite.py`

# 运行程序

``` bash
python main_qt.py
```


# DEBUG

1. 将 .ui 文件转为 .py 文件

``` bash
pyuic6 window.ui -o window.py
```