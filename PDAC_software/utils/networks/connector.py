import os
import paramiko
from scp import SCPClient
from pathlib import PurePosixPath
from contextlib import contextmanager
import logging

class ServerConnector:
    def __init__(self, host="connect.bjb2.seetacloud.com", 
                 port=11956, username="root", password="14rWMVlS93jU", timeout=10,
                 mandeville=r"/root/autodl-tmp/Mandeville", conda_path=r"/root/miniconda3/etc/profile.d/conda.sh"):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.timeout = timeout
        self.ssh = None
        self.scp = None

        self.remote_mandeville = PurePosixPath(mandeville)
        self.undone_dir = self.remote_mandeville / "undone"
        self.done_dir = self.remote_mandeville / "done"
        self.conda_path = conda_path
        
        # 设置日志
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)

    def connect(self):
        try:
            self.logger.info("正在连接服务器 ({self.host}:{self.port})...")
            self.ssh = paramiko.SSHClient()
            self.ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            self.ssh.connect(
                hostname=self.host,
                port=self.port,
                username=self.username,
                password=self.password,
                timeout=self.timeout
            )
            
            self.scp = SCPClient(self.ssh.get_transport())
            self.logger.info("服务器连接成功！")
            return True
            
        except paramiko.AuthenticationException:
            self.logger.error("认证失败：用户名或密码错误")
            return False
        except paramiko.SSHException as e:
            self.logger.error(f"SSH连接错误: {e}")
            return False
        except Exception as e:
            self.logger.error(f"连接失败: {e}")
            return False

    def upload_file(self, local_path, remote_dir, remote_filename):
        if not self.scp:
            self.logger.error("未建立连接，无法上传文件")
            return False
            
        try:
            remote_path = remote_dir / remote_filename
            self.logger.info(f"上传文件到服务器: {local_path} -> {remote_path}")
            remote_real_path = self.remote_mandeville / remote_path
            self.scp.put(local_path, remote_real_path)
            self.logger.info("文件上传成功")
            return True
        except Exception as e:
            self.logger.error(f"文件上传失败: {e}")
            return False

    def file_exists(self, remote_dir, remote_filename):
        if not self.ssh:
            self.logger.error("未建立连接，无法检查文件是否存在")
            return False
            
        try:
            remote_path = remote_dir / remote_filename
            stdin, stdout, stderr = self.ssh.exec_command(f"ls -la {remote_path}")
            exit_status = stdout.channel.recv_exit_status()
            
            if exit_status == 0:
                return True
            else:
                return False
                
        except Exception as e:
            self.logger.error(f"检查文件存在性失败: {e}")
            return False

    def download_file(self, remote_dir, remote_filename, local_path):
        if not self.scp:
            self.logger.error("未建立连接，无法下载文件")
            return False
            
        try:
            remote_path = remote_dir / remote_filename
            self.logger.info(f"正在下载文件: {remote_path} -> {local_path}")
            self.scp.get(remote_path, local_path)
            self.logger.info(f"文件已保存至本地: {local_path}")
            return True
        except Exception as e:
            self.logger.error(f"文件下载失败: {e}")
            return False

    def execute_command(self, command, timeout=30, working_dir=None, conda_env=None):
        if not self.ssh:
            self.logger.error("未建立连接，无法执行命令")
            return -1, "", "未建立连接"
            
        try:
            # 构建完整的命令，包括目录切换和conda环境激活
            full_command = self._build_command(command, working_dir, conda_env)
            
            self.logger.info(f"正在执行远程命令: {full_command}")
            stdin, stdout, stderr = self.ssh.exec_command(full_command, timeout=timeout)
            
            # 等待命令完成并检查退出状态
            exit_status = stdout.channel.recv_exit_status()
            stdout_content = stdout.read().decode('utf-8')
            stderr_content = stderr.read().decode('utf-8')
            
            if exit_status == 0:
                self.logger.info("命令执行成功")
            else:
                self.logger.error(f"命令执行失败，退出码: {exit_status}")
                self.logger.error(f"错误信息: {stderr_content}")
            
            return exit_status, stdout_content, stderr_content
            
        except Exception as e:
            self.logger.error(f"命令执行失败: {e}")
            return -1, "", str(e)
    
    def _build_command(self, command, working_dir=None, conda_env=None, conda_prefix=None):
        parts = []
        
        if working_dir:
            parts.append(f"cd {working_dir}")
        
        if conda_env:
            # conda_init_script = "/root/miniconda3/etc/profile.d/conda.sh"
            conda_init_script = self.conda_path
            conda_activate_cmd = f"source {conda_init_script} && conda activate {conda_env}"
            parts.append(conda_activate_cmd)
        
        parts.append(command)
        
        return " && ".join(parts)

    def execute_command_with_bash_script(self, command, timeout=30, working_dir=None, conda_env=None):
        if not self.ssh:
            self.logger.error("未建立连接，无法执行命令")
            return -1, "", "未建立连接"
            
        try:
            # 构建bash脚本命令
            script_commands = []
            
            if working_dir:
                script_commands.append(f"cd {working_dir}")
            
            if conda_env:
                script_commands.append(f"source ~/.bashrc && conda activate {conda_env}")
            
            script_commands.append(command)
            
            # 将所有命令包装在bash -c中
            full_command = f'bash -c "{"; ".join(script_commands)}"'
            
            self.logger.info(f"正在执行远程命令: {full_command}")
            stdin, stdout, stderr = self.ssh.exec_command(full_command, timeout=timeout)
            
            # 等待命令完成并检查退出状态
            exit_status = stdout.channel.recv_exit_status()
            stdout_content = stdout.read().decode('utf-8')
            stderr_content = stderr.read().decode('utf-8')
            
            if exit_status == 0:
                self.logger.info("命令执行成功")
            else:
                self.logger.error(f"命令执行失败，退出码: {exit_status}")
                self.logger.error(f"错误信息: {stderr_content}")
            
            return exit_status, stdout_content, stderr_content
            
        except Exception as e:
            self.logger.error(f"命令执行失败: {e}")
            return -1, "", str(e)

    def close(self):
        """
        关闭SSH连接
        """
        try:
            if self.scp:
                self.scp.close()
                self.logger.info("SCP连接已关闭")
        except Exception as e:
            self.logger.warning(f"关闭SCP连接时出错: {e}")
        
        try:
            if self.ssh:
                self.ssh.close()
                self.logger.info("SSH连接已关闭")
        except Exception as e:
            self.logger.warning(f"关闭SSH连接时出错: {e}")
        
        self.scp = None
        self.ssh = None

    @contextmanager
    def connection(self):
        """
        上下文管理器，自动处理连接和关闭
        """
        connected = self.connect()
        if connected:
            try:
                yield self
            finally:
                self.close()
        else:
            yield None

    def __enter__(self):
        """支持with语句的入口"""
        connected = self.connect()
        if not connected:
            raise ConnectionError("无法建立SSH连接")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """支持with语句的出口"""
        self.close()


# 使用示例
if __name__ == "__main__":
    local_storage_root = r"D:\Warkspaces\Coding\PDAC_software\Mandeville"
    with ServerConnector() as connector:
        connector.upload_file(os.path.join(local_storage_root, r"test_file.txt"), r"test_file1.txt")
        # exit_status, stdout, stderr = ssh_client.execute_command("python3 /path/to/script.py")
        connector.download_file("PDAC_00.nii.gz", os.path.join(local_storage_root, r"PDAC_00.nii.gz"))
        # 连接会自动关闭
        