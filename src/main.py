"""GUI 启动脚本"""

import asyncio
import atexit
import ctypes
import multiprocessing
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from bilibili_api.utils import network
from loguru import logger
from qasync import QApplication, QEventLoop

from core.const import DATA_DIR, RESOURCE_DIR
from core.selftest import SELFTEST, write_report
from core.telemetry import TELEMETRY_FILE, configure_sentry, init_telemetry, install_loop_hook
from gui import MainWindow
from gui.qt_compat import install_style_compat


def create_application(args: list[str]) -> QApplication:
    """创建 Qt 应用，在窗口创建前设置任务栏标识和应用图标。"""
    if sys.platform == 'win32':
        result = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('MerlinCN.Kinoko7Danmaku')
        if result != 0:
            logger.warning(f'设置 Windows 任务栏应用标识失败：HRESULT 0x{result & 0xFFFFFFFF:08X}')

    app = QApplication(args)
    install_style_compat(app)
    app.setApplicationName('弹幕姬')
    app.setOrganizationName('弹幕姬')
    app.setWindowIcon(QIcon(str(RESOURCE_DIR / 'icon.ico')))
    return app


def run_selftest() -> int:
    """构建主窗口并绘制一帧，验证打包产物的依赖与资源

    不跑事件循环、不显示窗口，所以不会触发登录恢复、房间信息、更新检查等网络请求。

    Returns:
        进程退出码，0 表示通过；失败时 traceback 由 `core.selftest` 的钩子写进报告
    """
    # 自检不发送事件，也不走正式启动的容错分支：漏打包集成必须阻止发布。
    configure_sentry('')
    _app = create_application([sys.argv[0]])
    window = MainWindow()
    window.grab()
    write_report(f'ok\ntelemetry: {"已注入" if TELEMETRY_FILE.exists() else "未注入"}')
    return 0


def main() -> None:
    """主函数"""

    # 创建日志目录
    log_dir = DATA_DIR / 'logs'
    log_dir.mkdir(exist_ok=True)

    # 添加文件处理器
    logger.add(
        sink=str(log_dir / '{time:YYYY-MM-DD_HH}.log'),
        rotation='1 hour',  # 每小时轮转一次
        retention='30 days',  # 保留 30 天的日志
        level='INFO',  # 只记录 INFO 及以上级别
        encoding='utf-8',  # UTF-8 编码
        format='{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}',
        enqueue=True,  # 异步写入,避免阻塞
        compression='zip',  # 压缩旧日志文件
    )

    # 初始化错误上报（未配置 DSN 或用户关闭开关时自动跳过）
    init_telemetry()

    # 启用高 DPI 支持（Qt6 默认启用，这里只设置缩放策略）
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)

    app = create_application(sys.argv)

    # 取消 bilibili_api 的 atexit 回调，因为 qasync 事件循环会在 atexit 前关闭
    # 导致 run_until_complete 失败
    atexit.unregister(network.__clean)
    # 创建 qasync 事件循环
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)
    install_loop_hook(loop)
    # 创建主窗口
    window = MainWindow()
    window.show()

    # 使用事件循环运行应用
    with loop:
        loop.run_forever()


if __name__ == '__main__':
    multiprocessing.freeze_support()
    sys.exit(run_selftest() if SELFTEST else main())
