#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#
# SPDX-License-Identifier: GPL-3.0
#
# GNU Radio Python Flow Graph
# Title: PlutoSDR Spectrum Monitor
# Description: Use PlutoSDR to observe the real-time spectrum and waterfall
# GNU Radio version: 3.10.9.2

import signal
import sys
import threading

from PyQt5 import Qt, QtCore
from gnuradio import gr, iio, qtgui
from gnuradio.fft import window

try:
    import sip
except ModuleNotFoundError:
    from PyQt5 import sip


class test1(gr.top_block, Qt.QWidget):

    def __init__(self):
        gr.top_block.__init__(self, "PlutoSDR Spectrum Monitor", catch_exceptions=True)
        Qt.QWidget.__init__(self)

        self._init_window()
        self._init_variables()
        self._build_gui_blocks()
        self._build_pluto_source()
        self._connect_blocks()

    def _init_window(self):
        """初始化 Qt 窗口、滚动区域，以及窗口状态恢复。"""
        self.setWindowTitle("PlutoSDR Spectrum Monitor")
        qtgui.util.check_set_qss()
        try:
            self.setWindowIcon(Qt.QIcon.fromTheme("gnuradio-grc"))
        except BaseException as exc:
            print(f"Qt GUI: Could not set Icon: {str(exc)}", file=sys.stderr)

        self.top_scroll_layout = Qt.QVBoxLayout()
        self.setLayout(self.top_scroll_layout)

        self.top_scroll = Qt.QScrollArea()
        self.top_scroll.setFrameStyle(Qt.QFrame.NoFrame)
        self.top_scroll.setWidgetResizable(True)
        self.top_scroll_layout.addWidget(self.top_scroll)

        self.top_widget = Qt.QWidget()
        self.top_scroll.setWidget(self.top_widget)

        self.top_layout = Qt.QVBoxLayout(self.top_widget)
        self.top_grid_layout = Qt.QGridLayout()
        self.top_layout.addLayout(self.top_grid_layout)

        self.settings = Qt.QSettings("GNU Radio", "test1")
        try:
            geometry = self.settings.value("geometry")
            if geometry:
                self.restoreGeometry(geometry)
        except BaseException as exc:
            print(f"Qt GUI: Could not restore geometry: {str(exc)}", file=sys.stderr)

    def _init_variables(self):
        """第一部分：定义学习时最重要的几个变量。"""
        self._lock = threading.RLock()

        # 中心频率：决定 PlutoSDR 正在“听”哪个频段。
        self.freq = 2450000000

        # 采样率：决定一次能看到多宽的频谱范围。
        self.samp_rate = 10000000
        self.init_samp_rate = 10000000

        # 接收增益：决定接收信号被放大的程度。
        self.rx_gain = 40

        # 设备 URI：这里固定连接到指定 IP 的 PlutoSDR。
        self.pluto_uri = "ip:192.168.11.1"

    def _build_gui_blocks(self):
        """第二部分：创建界面控件和可视化图表。"""
        self._build_parameter_controls()
        self._build_frequency_sink()
        self._build_waterfall_sink()

    def _build_parameter_controls(self):
        """参数滑条会调用后面的 setter，从而联动硬件和图表。"""
        self._freq_range = qtgui.Range(70000000, 6000000000, 1000000, self.freq, 200)
        self._freq_win = qtgui.RangeWidget(
            self._freq_range,
            self.set_freq,
            "Center Frequency (Hz)",
            "counter_slider",
            int,
            QtCore.Qt.Horizontal,
        )
        self.top_grid_layout.addWidget(self._freq_win, 0, 0, 1, 1)

        self._samp_rate_range = qtgui.Range(1000000, 20000000, 1000000, self.samp_rate, 200)
        self._samp_rate_win = qtgui.RangeWidget(
            self._samp_rate_range,
            self.set_samp_rate,
            "Sample Rate (Hz)",
            "counter_slider",
            int,
            QtCore.Qt.Horizontal,
        )
        self.top_grid_layout.addWidget(self._samp_rate_win, 0, 1, 1, 1)

        self._rx_gain_range = qtgui.Range(0, 71, 1, self.rx_gain, 200)
        self._rx_gain_win = qtgui.RangeWidget(
            self._rx_gain_range,
            self.set_rx_gain,
            "RX Gain (dB)",
            "counter_slider",
            float,
            QtCore.Qt.Horizontal,
        )
        self.top_grid_layout.addWidget(self._rx_gain_win, 0, 2, 1, 1)

        for row in range(0, 1):
            self.top_grid_layout.setRowStretch(row, 1)
        for col in range(0, 3):
            self.top_grid_layout.setColumnStretch(col, 1)

    def _build_frequency_sink(self):
        """频谱图用来看“当前这一瞬间”的能量分布。"""
        self.qtgui_freq_sink_x_0 = qtgui.freq_sink_c(
            1024,
            window.WIN_BLACKMAN_hARRIS,
            self.freq,
            self.samp_rate,
            "",
            1,
            None,
        )
        self.qtgui_freq_sink_x_0.set_update_time(0.10)
        self.qtgui_freq_sink_x_0.set_y_axis(-140, 10)
        self.qtgui_freq_sink_x_0.set_y_label("Spectrum", "dB")
        self.qtgui_freq_sink_x_0.set_trigger_mode(qtgui.TRIG_MODE_FREE, 0.0, 0, "")
        self.qtgui_freq_sink_x_0.enable_autoscale(True)
        self.qtgui_freq_sink_x_0.enable_grid(True)
        self.qtgui_freq_sink_x_0.set_fft_average(1.0)
        self.qtgui_freq_sink_x_0.enable_axis_labels(True)
        self.qtgui_freq_sink_x_0.enable_control_panel(False)
        self.qtgui_freq_sink_x_0.set_fft_window_normalized(False)
        self.qtgui_freq_sink_x_0.set_line_label(0, "RX")
        self.qtgui_freq_sink_x_0.set_line_width(0, 1)
        self.qtgui_freq_sink_x_0.set_line_color(0, "blue")
        self.qtgui_freq_sink_x_0.set_line_alpha(0, 1.0)

        self._qtgui_freq_sink_x_0_win = sip.wrapinstance(
            self.qtgui_freq_sink_x_0.qwidget(), Qt.QWidget
        )
        self.top_grid_layout.addWidget(self._qtgui_freq_sink_x_0_win, 1, 0, 2, 2)

        for row in range(1, 3):
            self.top_grid_layout.setRowStretch(row, 1)
        for col in range(0, 2):
            self.top_grid_layout.setColumnStretch(col, 1)

    def _build_waterfall_sink(self):
        """瀑布图用来看“随时间变化”的信号活动，更容易看到突发信号。"""
        self.qtgui_waterfall_sink_x_0 = qtgui.waterfall_sink_c(
            1024,
            window.WIN_BLACKMAN_hARRIS,
            self.freq,
            self.samp_rate,
            "",
            1,
            None,
        )
        self.qtgui_waterfall_sink_x_0.set_update_time(0.10)
        self.qtgui_waterfall_sink_x_0.enable_grid(False)
        self.qtgui_waterfall_sink_x_0.enable_axis_labels(True)
        self.qtgui_waterfall_sink_x_0.set_line_label(0, "RX")
        self.qtgui_waterfall_sink_x_0.set_color_map(0, 0)
        self.qtgui_waterfall_sink_x_0.set_line_alpha(0, 1.0)
        self.qtgui_waterfall_sink_x_0.set_intensity_range(-140, 10)

        self._qtgui_waterfall_sink_x_0_win = sip.wrapinstance(
            self.qtgui_waterfall_sink_x_0.qwidget(), Qt.QWidget
        )
        self.top_grid_layout.addWidget(self._qtgui_waterfall_sink_x_0_win, 3, 0, 2, 2)

        for row in range(3, 5):
            self.top_grid_layout.setRowStretch(row, 1)
        for col in range(0, 2):
            self.top_grid_layout.setColumnStretch(col, 1)

    def _build_pluto_source(self):
        """第三部分：创建 PlutoSDR 数据源，并把初始化参数写进去。"""
        # fmcomms2_source_fc32 是 GNU Radio 中用于 AD936x/PlutoSDR 的 IIO 源块。
        # 第一个参数是设备地址，第二个参数表示启用的接收通道。
        self.iio_pluto_source_0 = iio.fmcomms2_source_fc32(
            self.pluto_uri if self.pluto_uri else iio.get_pluto_uri(),
            [True, True],
            32768,
        )
        self.iio_pluto_source_0.set_len_tag_key("packet_len")
        self.iio_pluto_source_0.set_frequency(self.freq)
        self.iio_pluto_source_0.set_samplerate(self.samp_rate)

        # 这里使用手动增益，便于学习时观察增益变化对噪声底和信号强度的影响。
        self.iio_pluto_source_0.set_gain_mode(0, "manual")
        self.iio_pluto_source_0.set_gain(0, self.rx_gain)
        self.iio_pluto_source_0.set_quadrature(True)
        self.iio_pluto_source_0.set_rfdc(True)
        self.iio_pluto_source_0.set_bbdc(True)
        self.iio_pluto_source_0.set_filter_params("Auto", "", 0, 0)

    def _connect_blocks(self):
        """第四部分：把 PlutoSDR 的 IQ 数据同时送到两个显示窗口。"""
        self.connect((self.iio_pluto_source_0, 0), (self.qtgui_freq_sink_x_0, 0))
        self.connect((self.iio_pluto_source_0, 0), (self.qtgui_waterfall_sink_x_0, 0))

    def closeEvent(self, event):
        self.settings = Qt.QSettings("GNU Radio", "test1")
        self.settings.setValue("geometry", self.saveGeometry())
        self.stop()
        self.wait()
        event.accept()

    # ==================================================
    # Setters / Getters
    # ==================================================
    # 这一组方法对应上面的滑条控件。
    # 当你拖动滑条时，Qt 会调用对应 setter，然后同步更新硬件和图表。

    def get_samp_rate(self):
        return self.samp_rate

    def set_samp_rate(self, samp_rate):
        with self._lock:
            self.samp_rate = samp_rate

            # 采样率变化后，不仅 PlutoSDR 的接收带宽变了，
            # 两个图表横轴显示的频率跨度也要一起更新。
            self.iio_pluto_source_0.set_samplerate(self.samp_rate)
            self.qtgui_freq_sink_x_0.set_frequency_range(self.freq, self.samp_rate)
            self.qtgui_waterfall_sink_x_0.set_frequency_range(self.freq, self.samp_rate)

    def get_rx_gain(self):
        return self.rx_gain

    def set_rx_gain(self, rx_gain):
        with self._lock:
            self.rx_gain = rx_gain
            self.iio_pluto_source_0.set_gain(0, self.rx_gain)

    def get_pluto_uri(self):
        return self.pluto_uri

    def set_pluto_uri(self, pluto_uri):
        with self._lock:
            self.pluto_uri = pluto_uri

    def get_init_samp_rate(self):
        return self.init_samp_rate

    def set_init_samp_rate(self, init_samp_rate):
        with self._lock:
            self.init_samp_rate = init_samp_rate

    def get_freq(self):
        return self.freq

    def set_freq(self, freq):
        with self._lock:
            self.freq = freq

            # 中心频率变化后，PlutoSDR 会重新调谐到新的频点，
            # 同时两个图表也要把显示中心移动到这个频率。
            self.iio_pluto_source_0.set_frequency(self.freq)
            self.qtgui_freq_sink_x_0.set_frequency_range(self.freq, self.samp_rate)
            self.qtgui_waterfall_sink_x_0.set_frequency_range(self.freq, self.samp_rate)


def main(top_block_cls=test1, options=None):
    qapp = Qt.QApplication(sys.argv)
    tb = top_block_cls()
    tb.start()
    tb.show()

    def sig_handler(sig=None, frame=None):
        tb.stop()
        tb.wait()
        Qt.QApplication.quit()

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    timer = Qt.QTimer()
    timer.start(500)
    timer.timeout.connect(lambda: None)

    qapp.exec_()


if __name__ == '__main__':
    main()
