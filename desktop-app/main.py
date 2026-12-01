import sys
from pathlib import Path
from datetime import datetime

import pandas as pd
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QFrame, QTabWidget, QPushButton, QComboBox, QLineEdit, QSpinBox,
    QFormLayout, QMessageBox, QTableWidget, QTableWidgetItem, QHeaderView,
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

APP_DIR = Path(__file__).resolve().parent
DATA_FILE = APP_DIR / "data" / "sample_data.csv"


class MetricCard(QFrame):
    def __init__(self, title, value, subtitle=""):
        super().__init__()
        self.setObjectName("MetricCard")
        layout = QVBoxLayout(self)
        title_label = QLabel(title)
        title_label.setObjectName("CardTitle")
        self.value_label = QLabel(value)
        self.value_label.setObjectName("CardValue")
        subtitle_label = QLabel(subtitle)
        subtitle_label.setObjectName("CardSubtitle")
        layout.addWidget(title_label)
        layout.addWidget(self.value_label)
        layout.addWidget(subtitle_label)


class TemperatureChart(FigureCanvasQTAgg):
    def __init__(self, df):
        figure = Figure(figsize=(8, 3.5))
        super().__init__(figure)
        ax = figure.add_subplot(111)

        if not df.empty:
            plot_df = df.tail(24).copy()
            if "timestamp" in plot_df.columns:
                plot_df["timestamp"] = pd.to_datetime(plot_df["timestamp"], errors="coerce")
                plot_df = plot_df.dropna(subset=["timestamp"])
                x = plot_df["timestamp"].dt.strftime("%m/%d %H:%M")
            else:
                x = list(range(len(plot_df)))

            if "indoor_temperature" in plot_df.columns:
                ax.plot(x, plot_df["indoor_temperature"], marker="o", label="Indoor")
            if "outdoor_temperature" in plot_df.columns:
                ax.plot(x, plot_df["outdoor_temperature"], marker="o", label="Outdoor")

        ax.set_title("Temperature Trend")
        ax.set_ylabel("Temperature (°C)")
        ax.grid(True, alpha=0.2)
        ax.legend()
        ax.tick_params(axis="x", rotation=35)
        figure.tight_layout()


class EnvironmentalMonitor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Environmental Monitoring System")
        self.resize(1200, 760)
        self.df = self.load_data()
        self.build_ui()
        self.start_clock()

    def load_data(self):
        try:
            df = pd.read_csv(DATA_FILE)
            if "timestamp" in df.columns:
                df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
            return df
        except Exception:
            return pd.DataFrame()

    def latest_value(self, column, fallback="--"):
        if self.df.empty or column not in self.df.columns:
            return fallback
        value = self.df.iloc[-1][column]
        if pd.isna(value):
            return fallback
        return value

    def build_ui(self):
        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(25, 20, 25, 20)
        main_layout.setSpacing(15)

        header = QHBoxLayout()
        title_area = QVBoxLayout()
        title = QLabel("Environmental Monitoring System")
        title.setObjectName("MainTitle")
        self.location_label = QLabel("Ramro Mato • Monitoring Site 01")
        self.location_label.setObjectName("LocationText")
        title_area.addWidget(title)
        title_area.addWidget(self.location_label)
        header.addLayout(title_area)
        header.addStretch()

        time_area = QVBoxLayout()
        self.time_label = QLabel()
        self.time_label.setObjectName("TimeText")
        self.time_label.setAlignment(Qt.AlignRight)
        self.date_label = QLabel()
        self.date_label.setObjectName("DateText")
        self.date_label.setAlignment(Qt.AlignRight)
        time_area.addWidget(self.time_label)
        time_area.addWidget(self.date_label)
        header.addLayout(time_area)
        main_layout.addLayout(header)

        tabs = QTabWidget()
        tabs.addTab(self.create_dashboard(), "Dashboard")
        tabs.addTab(self.create_history(), "History")
        tabs.addTab(self.create_device_setup(), "Device Setup")
        tabs.addTab(self.create_firmware_page(), "Firmware")
        main_layout.addWidget(tabs)

        self.setCentralWidget(main_widget)
        self.apply_style()

    def create_dashboard(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(18)

        status_layout = QHBoxLayout()
        status = QLabel("● SYSTEM ONLINE")
        status.setObjectName("OnlineStatus")

        latest_timestamp = "Unknown"
        if not self.df.empty and "timestamp" in self.df.columns:
            ts = self.df.iloc[-1]["timestamp"]
            if pd.notna(ts):
                latest_timestamp = pd.to_datetime(ts).strftime("%Y-%m-%d %I:%M %p")

        last_update = QLabel(f"Last sensor update: {latest_timestamp}")
        last_update.setObjectName("SecondaryText")
        status_layout.addWidget(status)
        status_layout.addStretch()
        status_layout.addWidget(last_update)
        layout.addLayout(status_layout)

        cards = QHBoxLayout()
        indoor_temp = self.latest_value("indoor_temperature")
        indoor_hum = self.latest_value("indoor_humidity")
        outdoor_temp = self.latest_value("outdoor_temperature")
        outdoor_hum = self.latest_value("outdoor_humidity")

        cards.addWidget(MetricCard("Indoor Temperature", f"{float(indoor_temp):.1f} °C" if indoor_temp != "--" else "--", "SHT31 Indoor Sensor"))
        cards.addWidget(MetricCard("Indoor Humidity", f"{float(indoor_hum):.0f} %" if indoor_hum != "--" else "--", "Relative Humidity"))
        cards.addWidget(MetricCard("Outdoor Temperature", f"{float(outdoor_temp):.1f} °C" if outdoor_temp != "--" else "--", "SHT31 Outdoor Sensor"))
        cards.addWidget(MetricCard("Outdoor Humidity", f"{float(outdoor_hum):.0f} %" if outdoor_hum != "--" else "--", "Relative Humidity"))
        layout.addLayout(cards)

        summary_layout = QHBoxLayout()
        if not self.df.empty and "indoor_temperature" in self.df.columns:
            series = pd.to_numeric(self.df["indoor_temperature"], errors="coerce").dropna()
        else:
            series = pd.Series(dtype=float)

        avg = series.mean() if not series.empty else None
        max_v = series.max() if not series.empty else None
        min_v = series.min() if not series.empty else None

        summary_layout.addWidget(MetricCard("Today's Average", f"{avg:.1f} °C" if avg is not None else "--", "Indoor Temperature"))
        summary_layout.addWidget(MetricCard("Today's Maximum", f"{max_v:.1f} °C" if max_v is not None else "--", "Indoor Temperature"))
        summary_layout.addWidget(MetricCard("Today's Minimum", f"{min_v:.1f} °C" if min_v is not None else "--", "Indoor Temperature"))
        layout.addLayout(summary_layout)

        layout.addWidget(TemperatureChart(self.df))
        return page

    def create_history(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        top = QHBoxLayout()
        heading = QLabel("Historical Environmental Data")
        heading.setObjectName("SectionTitle")
        self.range_selector = QComboBox()
        self.range_selector.addItems(["Today", "Last 7 Days", "Last 30 Days"])
        top.addWidget(heading)
        top.addStretch()
        top.addWidget(QLabel("Time Range:"))
        top.addWidget(self.range_selector)
        layout.addLayout(top)

        display_df = self.df.tail(50).copy()
        columns = [
            ("timestamp", "Time"),
            ("indoor_temperature", "Indoor Temp"),
            ("indoor_humidity", "Indoor Humidity"),
            ("outdoor_temperature", "Outdoor Temp"),
            ("outdoor_humidity", "Outdoor Humidity"),
            ("outdoor_status", "Status"),
        ]

        table = QTableWidget(len(display_df), len(columns))
        table.setHorizontalHeaderLabels([label for _, label in columns])
        for row_idx, (_, row) in enumerate(display_df.iterrows()):
            for col_idx, (key, _) in enumerate(columns):
                value = row.get(key, "")
                if key == "timestamp" and pd.notna(value):
                    try:
                        value = pd.to_datetime(value).strftime("%Y-%m-%d %I:%M %p")
                    except Exception:
                        pass
                table.setItem(row_idx, col_idx, QTableWidgetItem(str(value)))

        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(table)
        return page

    def create_device_setup(self):
        page = QWidget()
        outer_layout = QVBoxLayout(page)

        heading = QLabel("Device Configuration")
        heading.setObjectName("SectionTitle")
        description = QLabel("Configure the ESP32 without manually editing Arduino source code.")
        description.setObjectName("SecondaryText")
        outer_layout.addWidget(heading)
        outer_layout.addWidget(description)

        form = QFormLayout()
        self.device_selector = QComboBox()
        self.device_selector.addItems(["Indoor ESP32", "Outdoor ESP32"])
        self.wifi_name = QLineEdit()
        self.wifi_name.setPlaceholderText("Enter Wi-Fi network name")
        self.wifi_password = QLineEdit()
        self.wifi_password.setEchoMode(QLineEdit.Password)
        self.wifi_password.setPlaceholderText("Enter Wi-Fi password")
        self.interval = QSpinBox()
        self.interval.setRange(1, 1440)
        self.interval.setValue(15)
        self.interval.setSuffix(" minutes")

        form.addRow("Device:", self.device_selector)
        form.addRow("Wi-Fi Name:", self.wifi_name)
        form.addRow("Wi-Fi Password:", self.wifi_password)
        form.addRow("Update Interval:", self.interval)
        outer_layout.addLayout(form)

        save_button = QPushButton("Save Configuration")
        save_button.clicked.connect(self.save_configuration)
        outer_layout.addWidget(save_button, alignment=Qt.AlignLeft)

        note = QLabel("ESP32 transfer will be connected and tested later when the physical device is available.")
        note.setObjectName("SecondaryText")
        outer_layout.addWidget(note)
        outer_layout.addStretch()
        return page

    def create_firmware_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        heading = QLabel("ESP32 Firmware Installation")
        heading.setObjectName("SectionTitle")
        description = QLabel("Later, the client will connect the ESP32 using USB and install firmware from here.")
        description.setObjectName("SecondaryText")
        layout.addWidget(heading)
        layout.addWidget(description)
        layout.addWidget(MetricCard("Connected Device", "Not Connected", "Hardware testing will be completed later"))

        detect_button = QPushButton("Detect ESP32")
        detect_button.setEnabled(False)
        install_button = QPushButton("Install Firmware")
        install_button.setEnabled(False)
        layout.addWidget(detect_button, alignment=Qt.AlignLeft)
        layout.addWidget(install_button, alignment=Qt.AlignLeft)
        layout.addStretch()
        return page

    def save_configuration(self):
        wifi = self.wifi_name.text().strip()
        interval = self.interval.value()
        device = self.device_selector.currentText()

        if not wifi:
            QMessageBox.warning(self, "Missing Wi-Fi", "Please enter the Wi-Fi network name.")
            return

        QMessageBox.information(
            self,
            "Configuration Ready",
            f"{device}\n\nWi-Fi: {wifi}\nInterval: {interval} minutes\n\n"
            "The software interface is working.\nESP32 transfer will be added during hardware testing.",
        )

    def start_clock(self):
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_clock)
        self.timer.start(1000)
        self.update_clock()

    def update_clock(self):
        now = datetime.now()
        self.time_label.setText(now.strftime("%I:%M:%S %p"))
        self.date_label.setText(now.strftime("%A, %B %d, %Y"))

    def apply_style(self):
        self.setStyleSheet("""
            QMainWindow { background: #F4F7F6; }
            QWidget { font-family: Segoe UI; font-size: 14px; color: #1F2937; }
            #MainTitle { font-size: 28px; font-weight: 700; }
            #LocationText { color: #6B7280; font-size: 14px; }
            #TimeText { font-size: 22px; font-weight: 700; }
            #DateText { color: #6B7280; }
            #MetricCard { background: white; border: 1px solid #E5E7EB; border-radius: 12px; padding: 12px; }
            #CardTitle { color: #6B7280; font-size: 13px; }
            #CardValue { font-size: 28px; font-weight: 700; margin-top: 5px; }
            #CardSubtitle { color: #9CA3AF; font-size: 12px; }
            #OnlineStatus { color: #15803D; font-weight: 700; }
            #SecondaryText { color: #6B7280; }
            #SectionTitle { font-size: 20px; font-weight: 700; }
            QTabWidget::pane { border: none; background: white; border-radius: 10px; }
            QTabBar::tab { padding: 10px 20px; margin-right: 5px; }
            QTabBar::tab:selected { background: #DDEFE7; border-radius: 7px; font-weight: 600; }
            QLineEdit, QComboBox, QSpinBox { padding: 9px; border: 1px solid #D1D5DB; border-radius: 6px; background: white; }
            QPushButton { background: #246B55; color: white; padding: 10px 18px; border-radius: 6px; font-weight: 600; }
            QPushButton:hover { background: #1D5947; }
            QPushButton:disabled { background: #D1D5DB; color: #6B7280; }
            QTableWidget { background: white; border: 1px solid #E5E7EB; border-radius: 8px; }
        """)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = EnvironmentalMonitor()
    window.show()
    sys.exit(app.exec())
