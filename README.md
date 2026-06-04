There are 2 steps you should do when initiating the viewer.

# Step 1: start the segmentation server.

Please start a terminal at the path of 'PDAC_server', and follow the 'README.md' there.
Which means you should run these following commands in a **new terminal**:

```
cd /home/lixin/PDAC-viewer/PDAC_server
conda activate server310
python task_daemon.py
```

CAUTION: this terminal should not be closed while you using the app.

# Step 2: start the viewer app.

Please start another terminal at the path of 'PDAC_software', and follow the 'README.md' there.
Which means you should run these following commands in another **terminal**:

```
cd /home/lixin/PDAC-viewer/PDAC_software
conda activate app39
python main_qt.py
```

CAUTION:
1. this terminal maintains the app window, when you need to restart the app or just shut it down, you can either just click the 'x' on the top of the window (like any other app), or use 'CTRL + c' in this terminal, both of which have the same effect.
2. if the server works well, there is no need to restart the server with your app, which means they work seperately.