import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean

import qtawesome as qta
import serial
from serial.tools import list_ports

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPainter, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QFrame,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QStackedWidget,
    QComboBox,
    QLineEdit,
    QSpinBox,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
)
from PySide6.QtCharts import (
    QChart,
    QChartView,
    QBarSeries,
    QBarSet,
    QBarCategoryAxis,
    QValueAxis,
)

from config import (
    SITE_NAME,
    SITE_LOCATION,
    DEFAULT_INTERVAL_MINUTES,
)

from services.google_sheets import (
    load_environment_data,
)


# ============================================================
# APPLICATION SETTINGS
# ============================================================

APP_DIR = Path(__file__).resolve().parent

SAMPLE_FILE = (
    APP_DIR
    / "data"
    / "sample_data.csv"
)

APP_VERSION = "v0.5 USB"

BAUD_RATE = 115200

# If a sensor normally records every 15 minutes,
# no new reading for 45 minutes is considered stale.
STALE_AFTER_MINUTES = max(
    DEFAULT_INTERVAL_MINUTES * 3,
    45,
)


# ============================================================
# SAFE ICON
# ============================================================

def safe_icon(
    icon_name,
    color="#173D32",
):

    try:

        return qta.icon(
            icon_name,
            color=color,
        )

    except Exception:

        try:

            return qta.icon(
                "fa5s.circle",
                color=color,
            )

        except Exception:

            return QIcon()


# ============================================================
# DATA HELPERS
# ============================================================

def parse_timestamp(
    value,
):

    if isinstance(
        value,
        datetime,
    ):

        return value

    if value is None:

        return None

    text = str(
        value
    ).strip()

    if not text:

        return None

    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M",
    ]

    for fmt in formats:

        try:

            return datetime.strptime(
                text,
                fmt,
            )

        except ValueError:

            pass

    try:

        return datetime.fromisoformat(
            text
        )

    except Exception:

        return None


def latest_value(
    rows,
    key,
):

    for row in reversed(
        rows
    ):

        value = row.get(
            key
        )

        if value not in (
            None,
            "",
        ):

            return value

    return None


def numeric_values(
    rows,
    key,
):

    values = []

    for row in rows:

        value = row.get(
            key
        )

        if value in (
            None,
            "",
        ):

            continue

        try:

            values.append(
                float(
                    value
                )
            )

        except Exception:

            pass

    return values


def format_number(
    value,
    suffix="",
    decimals=1,
):

    if value in (
        None,
        "",
    ):

        return "--"

    try:

        return (
            f"{float(value):.{decimals}f}"
            f"{suffix}"
        )

    except Exception:

        return "--"


def latest_timestamp(
    rows,
):

    timestamps = []

    for row in rows:

        timestamp = parse_timestamp(
            row.get(
                "timestamp"
            )
        )

        if timestamp is not None:

            timestamps.append(
                timestamp
            )

    if not timestamps:

        return None

    return max(
        timestamps
    )


def format_timestamp(
    value,
):

    timestamp = parse_timestamp(
        value
    )

    if timestamp is None:

        return "--"

    return timestamp.strftime(
        "%Y-%m-%d %I:%M %p"
    )


def filter_rows(
    rows,
    selected_range,
):
    """
    Uses the actual current computer date.

    Old records are not treated as Today simply because
    they are the newest records in the spreadsheet.
    """

    now = datetime.now()

    if selected_range == "Today":

        filtered = []

        for row in rows:

            timestamp = parse_timestamp(
                row.get(
                    "timestamp"
                )
            )

            if (
                timestamp is not None
                and
                timestamp.date()
                == now.date()
            ):

                filtered.append(
                    row
                )

        return filtered


    if selected_range == "Last 7 Days":

        start_time = (
            now
            - timedelta(
                days=7
            )
        )


    elif selected_range == "Last 30 Days":

        start_time = (
            now
            - timedelta(
                days=30
            )
        )


    else:

        return list(
            rows
        )


    filtered = []

    for row in rows:

        timestamp = parse_timestamp(
            row.get(
                "timestamp"
            )
        )

        if timestamp is None:

            continue

        if (
            start_time
            <= timestamp
            <= now
        ):

            filtered.append(
                row
            )

    return filtered


def sensor_status(
    rows,
):

    timestamp = latest_timestamp(
        rows
    )

    if timestamp is None:

        return (
            False,
            "NO SENSOR DATA",
            "No valid sensor records found.",
            None,
        )

    age_minutes = (
        datetime.now()
        - timestamp
    ).total_seconds() / 60.0

    age_minutes = max(
        0,
        age_minutes,
    )

    online = (
        age_minutes
        <= STALE_AFTER_MINUTES
    )

    if online:

        return (
            True,
            "SENSOR ONLINE",
            "Recent sensor data is available.",
            timestamp,
        )

    if age_minutes >= 1440:

        detail = (
            f"Last reading was about "
            f"{age_minutes / 1440:.1f} day(s) ago."
        )

    else:

        detail = (
            f"Last reading was about "
            f"{age_minutes:.0f} minute(s) ago."
        )

    return (
        False,
        "SENSOR OFFLINE / DATA STALE",
        detail,
        timestamp,
    )


# ============================================================
# USB / SERIAL HELPERS
# ============================================================

def get_serial_ports():

    ports = []

    for port in list_ports.comports():

        ports.append(
            {
                "device":
                    port.device,

                "description":
                    (
                        port.description
                        or
                        "Serial Device"
                    ),
            }
        )

    return ports


def configure_esp32_over_usb(
    port_name,
    wifi_name,
    wifi_password,
    interval_minutes,
):

    if not port_name:

        return (
            False,
            "No COM port selected.",
        )

    if not wifi_name.strip():

        return (
            False,
            "Wi-Fi name cannot be empty.",
        )

    if not (
        1
        <= interval_minutes
        <= 1440
    ):

        return (
            False,
            "Interval must be between "
            "1 and 1440 minutes.",
        )

    connection = None

    try:

        connection = serial.Serial(
            port=port_name,
            baudrate=BAUD_RATE,
            timeout=0.25,
            write_timeout=2,
        )

        # Many ESP32 boards reset when serial opens.
        time.sleep(
            2.0
        )

        connection.reset_input_buffer()

        connection.reset_output_buffer()


        commands = [
            "CONFIG_BEGIN",
            f"SSID={wifi_name}",
            f"PASSWORD={wifi_password}",
            f"INTERVAL={interval_minutes}",
            "CONFIG_SAVE",
        ]


        responses = []


        for command in commands:

            connection.write(
                (
                    command
                    + "\n"
                ).encode(
                    "utf-8"
                )
            )

            connection.flush()


            deadline = (
                time.time()
                + 1.5
            )


            while (
                time.time()
                < deadline
            ):

                if (
                    connection.in_waiting
                    > 0
                ):

                    response = (
                        connection
                        .readline()
                        .decode(
                            "utf-8",
                            errors="ignore",
                        )
                        .strip()
                    )


                    if not response:

                        continue


                    responses.append(
                        response
                    )


                    if response.startswith(
                        "CONFIG_ERROR"
                    ):

                        return (
                            False,
                            response,
                        )


                    if response == "CONFIG_SAVED":

                        return (
                            True,
                            "Configuration saved successfully.\n\n"
                            "The ESP32 is restarting and will "
                            "use the new settings.",
                        )

                else:

                    time.sleep(
                        0.05
                    )


        expected = {
            "CONFIG_READY",
            "SSID_OK",
            "PASSWORD_OK",
            "INTERVAL_OK",
        }


        if expected.issubset(
            set(
                responses
            )
        ):

            return (
                True,
                "Configuration commands were accepted.\n\n"
                "The ESP32 should restart using "
                "the new settings.",
            )


        response_text = (
            "\n".join(
                responses
            )
            if responses
            else
            "No response received."
        )


        return (
            False,
            "The ESP32 did not confirm "
            "the configuration.\n\n"
            + response_text,
        )


    except serial.SerialException as error:

        return (
            False,
            "Could not communicate with "
            "the ESP32.\n\n"
            f"{error}\n\n"
            "Make sure the correct COM port is selected "
            "and Arduino Serial Monitor is closed.",
        )


    except Exception as error:

        return (
            False,
            str(
                error
            ),
        )


    finally:

        if (
            connection is not None
            and
            connection.is_open
        ):

            connection.close()


# ============================================================
# SENSOR CARD
# ============================================================

class SensorCard(
    QFrame
):

    def __init__(
        self,
        icon_name,
        title,
        value,
        subtitle,
        icon_color,
    ):

        super().__init__()

        self.setObjectName(
            "SensorCard"
        )

        layout = QVBoxLayout(
            self
        )

        layout.setContentsMargins(
            20,
            18,
            20,
            18,
        )

        layout.setSpacing(
            8
        )


        header = QHBoxLayout()


        icon = QLabel()

        icon.setPixmap(
            safe_icon(
                icon_name,
                color=icon_color,
            ).pixmap(
                30,
                30,
            )
        )


        title_label = QLabel(
            title
        )

        title_label.setObjectName(
            "CardTitle"
        )


        header.addWidget(
            icon
        )

        header.addSpacing(
            8
        )

        header.addWidget(
            title_label
        )

        header.addStretch()


        value_label = QLabel(
            value
        )

        value_label.setObjectName(
            "CardValue"
        )


        subtitle_label = QLabel(
            subtitle
        )

        subtitle_label.setObjectName(
            "MutedText"
        )


        layout.addLayout(
            header
        )

        layout.addSpacing(
            5
        )

        layout.addWidget(
            value_label
        )

        layout.addWidget(
            subtitle_label
        )


# ============================================================
# STAT CARD
# ============================================================

class StatCard(
    QFrame
):

    def __init__(
        self,
        title,
        value,
        subtitle="",
    ):

        super().__init__()

        self.setObjectName(
            "StatCard"
        )


        layout = QVBoxLayout(
            self
        )

        layout.setContentsMargins(
            18,
            15,
            18,
            15,
        )


        title_label = QLabel(
            title
        )

        title_label.setObjectName(
            "MutedText"
        )


        value_label = QLabel(
            value
        )

        value_label.setObjectName(
            "StatValue"
        )


        subtitle_label = QLabel(
            subtitle
        )

        subtitle_label.setObjectName(
            "SmallText"
        )


        layout.addWidget(
            title_label
        )

        layout.addWidget(
            value_label
        )

        layout.addWidget(
            subtitle_label
        )


# ============================================================
# TEMPERATURE BAR GRAPH
# ============================================================

class TemperatureBarChart(
    QChartView
):

    def __init__(
        self,
        rows,
    ):

        indoor = numeric_values(
            rows,
            "indoor_temperature",
        )

        outdoor = numeric_values(
            rows,
            "outdoor_temperature",
        )


        indoor_values = [
            min(
                indoor
            )
            if indoor
            else 0,

            mean(
                indoor
            )
            if indoor
            else 0,

            max(
                indoor
            )
            if indoor
            else 0,
        ]


        outdoor_values = [
            min(
                outdoor
            )
            if outdoor
            else 0,

            mean(
                outdoor
            )
            if outdoor
            else 0,

            max(
                outdoor
            )
            if outdoor
            else 0,
        ]


        indoor_set = QBarSet(
            "Indoor"
        )

        indoor_set.append(
            indoor_values
        )


        outdoor_set = QBarSet(
            "Outdoor"
        )

        outdoor_set.append(
            outdoor_values
        )


        series = QBarSeries()

        series.append(
            indoor_set
        )

        series.append(
            outdoor_set
        )


        chart = QChart()

        chart.addSeries(
            series
        )

        chart.setTitle(
            "Temperature Statistics"
        )

        chart.setAnimationOptions(
            QChart.SeriesAnimations
        )


        axis_x = QBarCategoryAxis()

        axis_x.append(
            [
                "Minimum",
                "Average",
                "Maximum",
            ]
        )

        chart.addAxis(
            axis_x,
            Qt.AlignBottom,
        )

        series.attachAxis(
            axis_x
        )


        maximum = max(
            indoor_values
            + outdoor_values
            + [30]
        )


        axis_y = QValueAxis()

        axis_y.setRange(
            0,
            maximum + 5,
        )

        axis_y.setTitleText(
            "Temperature (°C)"
        )


        chart.addAxis(
            axis_y,
            Qt.AlignLeft,
        )

        series.attachAxis(
            axis_y
        )


        chart.legend().setVisible(
            True
        )

        chart.legend().setAlignment(
            Qt.AlignBottom
        )


        super().__init__(
            chart
        )

        self.setRenderHint(
            QPainter.Antialiasing
        )

        self.setMinimumHeight(
            330
        )


# ============================================================
# MAIN WINDOW
# ============================================================

class EnvironmentalMonitor(
    QMainWindow
):

    def __init__(
        self,
    ):

        super().__init__()


        self.setWindowTitle(
            "Environmental Monitoring System"
        )

        self.resize(
            1320,
            820,
        )

        self.setMinimumSize(
            1050,
            650,
        )


        self.rows = []

        self.data_source = ""

        self.data_message = ""


        self.load_data()

        self.build_ui()

        self.start_clock()


    # ========================================================
    # LOAD DATA
    # ========================================================

    def load_data(
        self,
    ):

        try:

            (
                self.rows,
                self.data_source,
                self.data_message,

            ) = load_environment_data(
                SAMPLE_FILE
            )


        except Exception as error:

            self.rows = []

            self.data_source = (
                "Unavailable"
            )

            self.data_message = (
                "Could not load environmental data: "
                f"{error}"
            )


    # ========================================================
    # MAIN UI
    # ========================================================

    def build_ui(
        self,
    ):

        root = QWidget()


        root_layout = QHBoxLayout(
            root
        )

        root_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        root_layout.setSpacing(
            0
        )


        root_layout.addWidget(
            self.create_sidebar()
        )


        right = QWidget()


        right_layout = QVBoxLayout(
            right
        )

        right_layout.setContentsMargins(
            28,
            20,
            28,
            24,
        )


        # HEADER

        header = QHBoxLayout()


        location_area = QVBoxLayout()


        site = QLabel(
            SITE_NAME
        )

        site.setObjectName(
            "SiteName"
        )


        location = QLabel(
            SITE_LOCATION
        )

        location.setObjectName(
            "MutedText"
        )


        location_area.addWidget(
            site
        )

        location_area.addWidget(
            location
        )


        header.addLayout(
            location_area
        )

        header.addStretch()


        self.clock_label = QLabel()

        self.clock_label.setObjectName(
            "Clock"
        )

        self.clock_label.setAlignment(
            Qt.AlignRight
        )


        header.addWidget(
            self.clock_label
        )


        right_layout.addLayout(
            header
        )

        right_layout.addSpacing(
            10
        )


        # PAGES

        self.pages = QStackedWidget()


        self.pages.addWidget(
            self.create_dashboard()
        )

        self.pages.addWidget(
            self.create_analytics()
        )

        self.pages.addWidget(
            self.create_history()
        )

        self.pages.addWidget(
            self.create_weather()
        )

        self.pages.addWidget(
            self.create_device_setup()
        )


        right_layout.addWidget(
            self.pages
        )


        root_layout.addWidget(
            right,
            1,
        )


        self.setCentralWidget(
            root
        )


        self.apply_style()


    # ========================================================
    # SIDEBAR
    # ========================================================

    def create_sidebar(
        self,
    ):

        sidebar = QFrame()

        sidebar.setObjectName(
            "Sidebar"
        )

        sidebar.setFixedWidth(
            225
        )


        layout = QVBoxLayout(
            sidebar
        )

        layout.setContentsMargins(
            18,
            24,
            18,
            20,
        )


        logo_row = QHBoxLayout()


        logo = QLabel()

        logo.setPixmap(
            safe_icon(
                "fa5s.leaf",
                color="white",
            ).pixmap(
                32,
                32,
            )
        )


        title = QLabel(
            "ENVIRONMENT\nMONITOR"
        )

        title.setObjectName(
            "SidebarTitle"
        )


        logo_row.addWidget(
            logo
        )

        logo_row.addWidget(
            title
        )


        layout.addLayout(
            logo_row
        )

        layout.addSpacing(
            28
        )


        navigation = [
            (
                "fa5s.home",
                "Dashboard",
            ),
            (
                "fa5s.chart-bar",
                "Analytics",
            ),
            (
                "fa5s.history",
                "History",
            ),
            (
                "fa5s.cloud-sun",
                "Weather",
            ),
            (
                "fa5s.cog",
                "Device Setup",
            ),
        ]


        self.buttons = []


        for index, (
            icon_name,
            text,
        ) in enumerate(
            navigation
        ):

            button = QPushButton(
                safe_icon(
                    icon_name,
                    color="#D7E7DF",
                ),
                text,
            )


            button.setObjectName(
                "NavButton"
            )

            button.setCheckable(
                True
            )


            button.clicked.connect(
                lambda checked=False,
                i=index:
                    self.change_page(
                        i
                    )
            )


            self.buttons.append(
                button
            )

            layout.addWidget(
                button
            )


        self.buttons[
            0
        ].setChecked(
            True
        )


        layout.addStretch()


        version = QLabel(
            f"Client Application\nPrototype {APP_VERSION}"
        )

        version.setObjectName(
            "SidebarText"
        )


        layout.addWidget(
            version
        )


        return sidebar


    # ========================================================
    # CHANGE PAGE
    # ========================================================

    def change_page(
        self,
        index,
    ):

        self.pages.setCurrentIndex(
            index
        )


        for i, button in enumerate(
            self.buttons
        ):

            button.setChecked(
                i == index
            )


    # ========================================================
    # PAGE TEMPLATE
    # ========================================================

    def page_layout(
        self,
        title,
        description,
    ):

        page = QWidget()


        layout = QVBoxLayout(
            page
        )

        layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )


        heading = QLabel(
            title
        )

        heading.setObjectName(
            "PageTitle"
        )


        subtitle = QLabel(
            description
        )

        subtitle.setObjectName(
            "MutedText"
        )


        layout.addWidget(
            heading
        )

        layout.addWidget(
            subtitle
        )

        layout.addSpacing(
            15
        )


        return (
            page,
            layout,
        )


    # ========================================================
    # DASHBOARD
    # ========================================================

    def create_dashboard(
        self,
    ):

        (
            page,
            layout,

        ) = self.page_layout(
            "Environmental Overview",
            "Live indoor and outdoor monitoring",
        )


        (
            online,
            status_text,
            status_detail,
            last_time,

        ) = sensor_status(
            self.rows
        )


        # HERO

        hero = QFrame()

        hero.setObjectName(
            "HeroCard"
        )


        hero_layout = QHBoxLayout(
            hero
        )

        hero_layout.setContentsMargins(
            25,
            20,
            25,
            20,
        )


        weather_icon = QLabel()

        weather_icon.setPixmap(
            safe_icon(
                "fa5s.cloud-sun",
                color="#DB8D2B",
            ).pixmap(
                60,
                60,
            )
        )


        hero_layout.addWidget(
            weather_icon
        )


        text = QVBoxLayout()


        title = QLabel(
            (
                "Outdoor Conditions Now"
                if online
                else
                "Outdoor Sensor Not Currently Reporting"
            )
        )

        title.setObjectName(
            "HeroTitle"
        )


        value = QLabel(
            (
                format_number(
                    latest_value(
                        self.rows,
                        "outdoor_temperature",
                    ),
                    " °C",
                )
                if online
                else
                "--"
            )
        )

        value.setObjectName(
            "HeroValue"
        )


        if online:

            detail = (
                "SHT31 humidity: "
                +
                format_number(
                    latest_value(
                        self.rows,
                        "outdoor_humidity",
                    ),
                    " %",
                    0,
                )
            )


        else:

            detail = (
                "Last sensor record: "
                +
                (
                    last_time.strftime(
                        "%Y-%m-%d %I:%M %p"
                    )
                    if last_time
                    else
                    "--"
                )
            )


        detail_label = QLabel(
            detail
        )

        detail_label.setObjectName(
            "MutedText"
        )


        text.addWidget(
            title
        )

        text.addWidget(
            value
        )

        text.addWidget(
            detail_label
        )


        hero_layout.addLayout(
            text
        )

        hero_layout.addStretch()


        status = QLabel(
            "● "
            + status_text
        )

        status.setObjectName(
            (
                "OnlineStatus"
                if online
                else
                "OfflineStatus"
            )
        )


        hero_layout.addWidget(
            status
        )


        layout.addWidget(
            hero
        )


        # SENSOR CARDS

        cards = QGridLayout()

        cards.setSpacing(
            14
        )


        no_recent = (
            "No recent sensor data"
        )


        values = [
            (
                "fa5s.temperature-high",
                "Indoor Temperature",
                "indoor_temperature",
                " °C",
                1,
                "SHT31 indoor sensor",
                "#D86448",
            ),
            (
                "fa5s.tint",
                "Indoor Humidity",
                "indoor_humidity",
                " %",
                0,
                "Relative humidity",
                "#357AB7",
            ),
            (
                "fa5s.seedling",
                "Outdoor Temperature",
                "outdoor_temperature",
                " °C",
                1,
                "SHT31 outdoor sensor",
                "#398A60",
            ),
            (
                "fa5s.water",
                "Outdoor Humidity",
                "outdoor_humidity",
                " %",
                0,
                "Relative humidity",
                "#3B7FA6",
            ),
        ]


        for column, (
            icon_name,
            title_text,
            key,
            suffix,
            decimals,
            subtitle,
            color,

        ) in enumerate(
            values
        ):

            cards.addWidget(
                SensorCard(
                    icon_name,
                    title_text,
                    (
                        format_number(
                            latest_value(
                                self.rows,
                                key,
                            ),
                            suffix,
                            decimals,
                        )
                        if online
                        else
                        "--"
                    ),
                    (
                        subtitle
                        if online
                        else
                        no_recent
                    ),
                    color,
                ),
                0,
                column,
            )


            cards.setColumnStretch(
                column,
                1,
            )


        layout.addLayout(
            cards
        )


        # STATUS CARDS

        status_row = QHBoxLayout()


        status_row.addWidget(
            StatCard(
                "System Status",
                (
                    "Online"
                    if online
                    else
                    "Offline / Stale"
                ),
                status_detail,
            )
        )


        status_row.addWidget(
            StatCard(
                "Recording Interval",
                f"{DEFAULT_INTERVAL_MINUTES} min",
                "Current setting",
            )
        )


        status_row.addWidget(
            StatCard(
                "Data Source",
                self.data_source,
                "Environmental records",
            )
        )


        layout.addLayout(
            status_row
        )


        info = QLabel(
            self.data_message
        )

        info.setObjectName(
            "MutedText"
        )

        info.setWordWrap(
            True
        )


        layout.addWidget(
            info
        )

        layout.addStretch()


        return page


    # ========================================================
    # ANALYTICS
    # ========================================================

    def create_analytics(
        self,
    ):

        (
            page,
            layout,

        ) = self.page_layout(
            "Analytics",
            "Easy-to-read environmental statistics",
        )


        top = QHBoxLayout()


        top.addWidget(
            QLabel(
                "Time Range:"
            )
        )


        self.analytics_selector = QComboBox()

        self.analytics_selector.addItems(
            [
                "Today",
                "Last 7 Days",
                "Last 30 Days",
            ]
        )


        top.addWidget(
            self.analytics_selector
        )

        top.addStretch()


        layout.addLayout(
            top
        )


        self.analytics_container = QVBoxLayout()


        layout.addLayout(
            self.analytics_container
        )


        self.analytics_selector.currentTextChanged.connect(
            self.refresh_analytics
        )


        self.refresh_analytics(
            self.analytics_selector.currentText()
        )


        return page


    def clear_layout(
        self,
        layout,
    ):

        while (
            layout.count()
        ):

            item = layout.takeAt(
                0
            )


            if (
                item.widget()
                is not None
            ):

                item.widget().deleteLater()


            elif (
                item.layout()
                is not None
            ):

                self.clear_layout(
                    item.layout()
                )


    def refresh_analytics(
        self,
        selected_range,
    ):

        self.clear_layout(
            self.analytics_container
        )


        rows = filter_rows(
            self.rows,
            selected_range,
        )


        indoor = numeric_values(
            rows,
            "indoor_temperature",
        )


        outdoor = numeric_values(
            rows,
            "outdoor_temperature",
        )


        humidity = numeric_values(
            rows,
            "indoor_humidity",
        )


        if (
            not indoor
            and
            not outdoor
        ):

            empty = QLabel(
                f"No sensor data for {selected_range}.\n\n"
                "The monitoring system has no records "
                "inside this selected time range."
            )


            empty.setObjectName(
                "EmptyMessage"
            )

            empty.setAlignment(
                Qt.AlignCenter
            )

            empty.setWordWrap(
                True
            )

            empty.setMinimumHeight(
                330
            )


            self.analytics_container.addWidget(
                empty
            )


            return


        self.analytics_container.addWidget(
            TemperatureBarChart(
                rows
            )
        )


        statistics = QHBoxLayout()


        statistics.addWidget(
            StatCard(
                "Average Temperature",
                (
                    f"{mean(indoor):.1f} °C"
                    if indoor
                    else
                    "--"
                ),
                "Indoor",
            )
        )


        statistics.addWidget(
            StatCard(
                "Maximum Temperature",
                (
                    f"{max(indoor):.1f} °C"
                    if indoor
                    else
                    "--"
                ),
                "Indoor",
            )
        )


        statistics.addWidget(
            StatCard(
                "Minimum Temperature",
                (
                    f"{min(indoor):.1f} °C"
                    if indoor
                    else
                    "--"
                ),
                "Indoor",
            )
        )


        statistics.addWidget(
            StatCard(
                "Average Humidity",
                (
                    f"{mean(humidity):.0f} %"
                    if humidity
                    else
                    "--"
                ),
                "Indoor",
            )
        )


        self.analytics_container.addLayout(
            statistics
        )


        count = QLabel(
            f"{len(rows)} record(s) "
            f"found for {selected_range}."
        )

        count.setObjectName(
            "MutedText"
        )


        self.analytics_container.addWidget(
            count
        )


    # ========================================================
    # HISTORY
    # ========================================================

    def create_history(
        self,
    ):

        (
            page,
            layout,

        ) = self.page_layout(
            "History",
            "Historical environmental records",
        )


        top = QHBoxLayout()


        top.addWidget(
            QLabel(
                "Time Range:"
            )
        )


        self.history_selector = QComboBox()

        self.history_selector.addItems(
            [
                "Today",
                "Last 7 Days",
                "Last 30 Days",
            ]
        )


        top.addWidget(
            self.history_selector
        )

        top.addStretch()


        self.history_count = QLabel()

        self.history_count.setObjectName(
            "MutedText"
        )


        top.addWidget(
            self.history_count
        )


        layout.addLayout(
            top
        )


        self.history_message = QLabel()

        self.history_message.setObjectName(
            "MutedText"
        )

        self.history_message.setWordWrap(
            True
        )


        layout.addWidget(
            self.history_message
        )


        self.history_table = QTableWidget()

        self.history_table.setColumnCount(
            6
        )


        self.history_table.setHorizontalHeaderLabels(
            [
                "Timestamp",
                "Indoor °C",
                "Indoor RH",
                "Outdoor °C",
                "Outdoor RH",
                "Status",
            ]
        )


        self.history_table.verticalHeader().setVisible(
            False
        )

        self.history_table.setAlternatingRowColors(
            True
        )


        self.history_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )


        layout.addWidget(
            self.history_table
        )


        self.history_selector.currentTextChanged.connect(
            self.refresh_history
        )


        self.refresh_history(
            self.history_selector.currentText()
        )


        return page


    def refresh_history(
        self,
        selected_range,
    ):

        rows = filter_rows(
            self.rows,
            selected_range,
        )


        self.history_count.setText(
            f"{len(rows)} record(s)"
        )


        self.history_message.setText(
            (
                ""
                if rows
                else
                (
                    "No environmental records are "
                    f"available for {selected_range}."
                )
            )
        )


        display_rows = list(
            reversed(
                rows[
                    -100:
                ]
            )
        )


        self.history_table.setRowCount(
            len(
                display_rows
            )
        )


        fields = [
            "timestamp",
            "indoor_temperature",
            "indoor_humidity",
            "outdoor_temperature",
            "outdoor_humidity",
            "outdoor_status",
        ]


        for row_index, row in enumerate(
            display_rows
        ):

            for column_index, key in enumerate(
                fields
            ):

                value = row.get(
                    key,
                    "",
                )


                if key == "timestamp":

                    value = format_timestamp(
                        value
                    )


                if value is None:

                    value = ""


                self.history_table.setItem(
                    row_index,
                    column_index,
                    QTableWidgetItem(
                        str(
                            value
                        )
                    ),
                )


    # ========================================================
    # WEATHER
    # ========================================================

    def create_weather(
        self,
    ):

        (
            page,
            layout,

        ) = self.page_layout(
            "Local Weather",
            "Public weather for the monitoring location",
        )


        panel = QFrame()

        panel.setObjectName(
            "HeroCard"
        )


        row = QHBoxLayout(
            panel
        )

        row.setContentsMargins(
            25,
            25,
            25,
            25,
        )


        icon = QLabel()

        icon.setPixmap(
            safe_icon(
                "fa5s.cloud-sun",
                color="#DB8D2B",
            ).pixmap(
                80,
                80,
            )
        )


        row.addWidget(
            icon
        )


        text = QVBoxLayout()


        heading = QLabel(
            "Weather Integration"
        )

        heading.setObjectName(
            "HeroTitle"
        )


        message = QLabel(
            "This page will display public weather "
            "for the monitoring location.\n\n"
            "The public weather reading will remain "
            "separate from the actual SHT31 sensor reading."
        )

        message.setObjectName(
            "MutedText"
        )

        message.setWordWrap(
            True
        )


        text.addWidget(
            heading
        )

        text.addWidget(
            message
        )


        row.addLayout(
            text
        )

        row.addStretch()


        layout.addWidget(
            panel
        )

        layout.addStretch()


        return page


    # ========================================================
    # DEVICE SETUP
    # ========================================================

    def create_device_setup(
        self,
    ):

        (
            page,
            layout,

        ) = self.page_layout(
            "Device Setup",
            "Configure ESP32 without opening Arduino code",
        )


        card = QFrame()

        card.setObjectName(
            "FormCard"
        )


        form = QGridLayout(
            card
        )

        form.setContentsMargins(
            25,
            25,
            25,
            25,
        )

        form.setSpacing(
            15
        )


        # DEVICE

        self.device_selector = QComboBox()

        self.device_selector.addItems(
            [
                "Indoor ESP32",
                "Outdoor ESP32",
            ]
        )


        # COM PORT

        self.port_selector = QComboBox()


        self.refresh_ports_button = QPushButton(
            "Refresh Ports"
        )

        self.refresh_ports_button.clicked.connect(
            self.refresh_serial_ports
        )


        port_row = QHBoxLayout()

        port_row.addWidget(
            self.port_selector,
            1,
        )

        port_row.addWidget(
            self.refresh_ports_button
        )


        # WI-FI

        self.wifi_name = QLineEdit()

        self.wifi_name.setPlaceholderText(
            "Type Wi-Fi network name"
        )


        self.wifi_password = QLineEdit()

        self.wifi_password.setPlaceholderText(
            "Type Wi-Fi password"
        )

        self.wifi_password.setEchoMode(
            QLineEdit.Password
        )


        # INTERVAL

        self.interval = QSpinBox()

        self.interval.setRange(
            1,
            1440,
        )

        self.interval.setValue(
            DEFAULT_INTERVAL_MINUTES
        )

        self.interval.setSuffix(
            " minutes"
        )


        form.addWidget(
            QLabel(
                "Device"
            ),
            0,
            0,
        )

        form.addWidget(
            self.device_selector,
            0,
            1,
        )


        form.addWidget(
            QLabel(
                "USB / COM Port"
            ),
            1,
            0,
        )

        form.addLayout(
            port_row,
            1,
            1,
        )


        form.addWidget(
            QLabel(
                "Wi-Fi Name"
            ),
            2,
            0,
        )

        form.addWidget(
            self.wifi_name,
            2,
            1,
        )


        form.addWidget(
            QLabel(
                "Wi-Fi Password"
            ),
            3,
            0,
        )

        form.addWidget(
            self.wifi_password,
            3,
            1,
        )


        form.addWidget(
            QLabel(
                "Update Interval"
            ),
            4,
            0,
        )

        form.addWidget(
            self.interval,
            4,
            1,
        )


        self.configure_button = QPushButton(
            safe_icon(
                "fa5s.cog",
                color="white",
            ),
            "Configure ESP32",
        )

        self.configure_button.setObjectName(
            "PrimaryButton"
        )

        self.configure_button.clicked.connect(
            self.configure_selected_esp32
        )


        form.addWidget(
            self.configure_button,
            5,
            1,
        )


        layout.addWidget(
            card
        )


        self.device_status_label = QLabel(
            "Connect an ESP32 using USB "
            "and click Refresh Ports."
        )

        self.device_status_label.setObjectName(
            "MutedText"
        )

        self.device_status_label.setWordWrap(
            True
        )


        layout.addWidget(
            self.device_status_label
        )


        explanation = QLabel(
            "Client workflow:\n\n"
            "1. Connect the ESP32 using USB.\n"
            "2. Click Refresh Ports.\n"
            "3. Select the COM port.\n"
            "4. Select Indoor or Outdoor ESP32.\n"
            "5. Enter the Wi-Fi name and password.\n"
            "6. Choose the update interval.\n"
            "7. Click Configure ESP32.\n\n"
            "The ESP32 stores the settings and "
            "restarts automatically."
        )

        explanation.setObjectName(
            "MutedText"
        )

        explanation.setWordWrap(
            True
        )


        layout.addWidget(
            explanation
        )

        layout.addStretch()


        self.refresh_serial_ports()


        return page


    def refresh_serial_ports(
        self,
    ):

        self.port_selector.clear()


        ports = get_serial_ports()


        if not ports:

            self.port_selector.addItem(
                "No serial devices found",
                None,
            )

            self.configure_button.setEnabled(
                False
            )

            self.device_status_label.setText(
                "No USB serial device detected. "
                "Connect the ESP32 and click Refresh Ports."
            )

            return


        for port in ports:

            self.port_selector.addItem(
                (
                    f"{port['device']} - "
                    f"{port['description']}"
                ),
                port[
                    "device"
                ],
            )


        self.configure_button.setEnabled(
            True
        )

        self.device_status_label.setText(
            f"{len(ports)} serial device(s) detected."
        )


    def configure_selected_esp32(
        self,
    ):

        port_name = (
            self.port_selector.currentData()
        )

        wifi_name = (
            self.wifi_name.text().strip()
        )

        wifi_password = (
            self.wifi_password.text()
        )

        interval_minutes = (
            self.interval.value()
        )

        device_name = (
            self.device_selector.currentText()
        )


        if not port_name:

            QMessageBox.warning(
                self,
                "ESP32 Not Found",
                "Connect the ESP32 using USB "
                "and select its COM port.",
            )

            return


        if not wifi_name:

            QMessageBox.warning(
                self,
                "Wi-Fi Required",
                "Please enter the Wi-Fi network name.",
            )

            return


        confirmation = QMessageBox.question(
            self,
            "Configure ESP32",
            f"Device: {device_name}\n"
            f"Port: {port_name}\n"
            f"Wi-Fi: {wifi_name}\n"
            f"Interval: {interval_minutes} minutes\n\n"
            "Send these settings to the ESP32?",
            QMessageBox.Yes
            |
            QMessageBox.No,
        )


        if (
            confirmation
            != QMessageBox.Yes
        ):

            return


        self.configure_button.setEnabled(
            False
        )

        self.configure_button.setText(
            "Configuring..."
        )

        self.device_status_label.setText(
            "Sending configuration to ESP32..."
        )


        QApplication.processEvents()


        success, message = (
            configure_esp32_over_usb(
                port_name,
                wifi_name,
                wifi_password,
                interval_minutes,
            )
        )


        self.configure_button.setEnabled(
            True
        )

        self.configure_button.setText(
            "Configure ESP32"
        )


        if success:

            self.device_status_label.setText(
                "Configuration saved successfully."
            )

            self.wifi_password.clear()


            QMessageBox.information(
                self,
                "ESP32 Configured",
                message,
            )


        else:

            self.device_status_label.setText(
                "Configuration failed."
            )


            QMessageBox.critical(
                self,
                "Configuration Failed",
                message,
            )


    # ========================================================
    # CLOCK
    # ========================================================

    def start_clock(
        self,
    ):

        self.timer = QTimer(
            self
        )

        self.timer.timeout.connect(
            self.update_clock
        )

        self.timer.start(
            1000
        )

        self.update_clock()


    def update_clock(
        self,
    ):

        self.clock_label.setText(
            datetime.now().strftime(
                "%I:%M:%S %p\n"
                "%A, %B %d, %Y"
            )
        )


    # ========================================================
    # STYLE
    # ========================================================

    def apply_style(
        self,
    ):

        self.setStyleSheet(
            """
            QMainWindow {
                background: #F3F6F4;
            }

            QWidget {
                font-family: "Segoe UI";
                font-size: 14px;
                color: #1D2B25;
            }

            #Sidebar {
                background: #173D32;
            }

            #SidebarTitle {
                color: white;
                font-size: 15px;
                font-weight: 800;
            }

            #SidebarText {
                color: #BFD4CB;
                font-size: 12px;
            }

            #NavButton {
                background: transparent;
                color: #D7E7DF;
                border: none;
                text-align: left;
                padding: 12px;
                border-radius: 9px;
                font-weight: 600;
            }

            #NavButton:hover {
                background: #245445;
            }

            #NavButton:checked {
                background: #E7F2ED;
                color: #173D32;
            }

            #SiteName {
                font-size: 18px;
                font-weight: 800;
            }

            #Clock {
                font-size: 15px;
                font-weight: 700;
                color: #40554C;
            }

            #PageTitle {
                font-size: 27px;
                font-weight: 800;
            }

            #MutedText {
                color: #6D7E77;
            }

            #SmallText {
                color: #96A29D;
                font-size: 11px;
            }

            #HeroCard,
            #SensorCard,
            #StatCard,
            #FormCard {
                background: white;
                border: 1px solid #E0E8E4;
                border-radius: 14px;
            }

            #HeroTitle {
                font-size: 18px;
                font-weight: 700;
            }

            #HeroValue {
                font-size: 38px;
                font-weight: 800;
                color: #173D32;
            }

            #CardTitle {
                color: #687870;
                font-weight: 600;
            }

            #CardValue {
                font-size: 29px;
                font-weight: 800;
                color: #17251F;
            }

            #StatValue {
                font-size: 21px;
                font-weight: 800;
                color: #173D32;
            }

            #OnlineStatus {
                background: #E5F5EB;
                color: #177244;
                border-radius: 10px;
                padding: 7px 12px;
                font-weight: 700;
            }

            #OfflineStatus {
                background: #FFF1E6;
                color: #B45309;
                border-radius: 10px;
                padding: 7px 12px;
                font-weight: 700;
            }

            #EmptyMessage {
                background: white;
                color: #6D7E77;
                border: 1px solid #E0E8E4;
                border-radius: 14px;
                padding: 30px;
                font-size: 15px;
            }

            QLineEdit,
            QComboBox,
            QSpinBox {
                min-height: 38px;
                background: white;
                border: 1px solid #CAD7D1;
                border-radius: 8px;
                padding: 0 10px;
            }

            QLineEdit:focus,
            QComboBox:focus,
            QSpinBox:focus {
                border: 1px solid #256D4A;
            }

            QPushButton {
                min-height: 38px;
                border-radius: 8px;
                padding: 0 15px;
                font-weight: 700;
            }

            #PrimaryButton {
                background: #256D4A;
                color: white;
                border: none;
            }

            #PrimaryButton:hover {
                background: #1C583B;
            }

            QPushButton:disabled {
                background: #E2E7E5;
                color: #89958F;
            }

            QTableWidget {
                background: white;
                border: 1px solid #E0E8E4;
                gridline-color: #EDF1EF;
                alternate-background-color: #F7F9F8;
            }

            QHeaderView::section {
                background: #EDF4F0;
                color: #314A40;
                border: none;
                padding: 9px;
                font-weight: 700;
            }
            """
        )


# ============================================================
# START APPLICATION
# ============================================================

if __name__ == "__main__":

    print(
        "Starting Environmental Monitor from:"
    )

    print(
        Path(
            __file__
        ).resolve()
    )

    print(
        f"Client application version: {APP_VERSION}"
    )


    app = QApplication(
        sys.argv
    )


    window = EnvironmentalMonitor()

    window.show()


    sys.exit(
        app.exec()
    )