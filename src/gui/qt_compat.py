"""应用级 Qt 原生样式兼容处理。"""

from PySide6.QtWidgets import QApplication, QProxyStyle, QStyle, QStyleOption, QWidget


class _Windows11Style(QProxyStyle):
    """保留 Windows 11 原生样式，修正菜单箭头对像素字号的处理。"""

    def pixelMetric(
        self,
        metric: QStyle.PixelMetric,
        option: QStyleOption | None = None,
        widget: QWidget | None = None,
    ) -> int:
        """像素字体没有点字号，此时使用原生样式自带的默认箭头尺寸。"""
        if metric == QStyle.PixelMetric.PM_MenuButtonIndicator and widget is not None and widget.font().pixelSize() > 0:
            return super().pixelMetric(metric, option, None)
        return super().pixelMetric(metric, option, widget)


def install_style_compat(app: QApplication) -> None:
    """只在应用实际使用 Windows 11 原生样式时安装代理。"""
    style = app.style()
    if isinstance(style, _Windows11Style) or style.name().lower() != 'windows11':
        return
    app.setStyle(_Windows11Style(style.name()))
