import sys
from datetime import datetime
from pathlib import Path
from statistics import mean

import qtawesome as qta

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
    load_environment_data
)


# ============================================================
# FILE PATHS
# ============================================================

APP_DIR = Path(__file__).resolve().parent

SAMPLE_FILE = (
    APP_DIR
    / "data"
    / "sample_data.csv"
)


# ============================================================
# SAFE ICON
# ============================================================

def safe_icon(
    icon_name,
    color="#173D32"
):
    """
    Prevents an invalid QtAwesome icon from crashing the app.
    """

    try:
        return qta.icon(
            icon_name,
            color=color
        )

    except Exception as error:

        print(
            f"Icon warning: {icon_name}",
            error
        )

        # Fallback icon
        try:
            return qta.icon(
                "fa5s.circle",
                color=color
            )

        except Exception:
            return QIcon()


# ============================================================
# DATA HELPERS
# ============================================================

def get_numeric_values(
    rows,
    key
):

    values = []

    for row in rows:

        value = row.get(key)

        if isinstance(
            value,
            (int, float)
        ):

            values.append(
                float(value)
            )

    return values


def latest_value(
    rows,
    key
):

    for row in reversed(rows):

        value = row.get(key)

        if value not in (
            None,
            ""
        ):
            return value

    return None


def format_number(
    value,
    suffix="",
    decimals=1
):

    if value is None:
        return "--"

    try:

        return (
            f"{float(value):.{decimals}f}"
            f"{suffix}"
        )

    except Exception:
        return "--"


# ============================================================
# SENSOR CARD
# ============================================================

class SensorCard(QFrame):

    def __init__(
        self,
        icon_name,
        title,
        value,
        subtitle,
        icon_color
    ):

        super().__init__()

        self.setObjectName(
            "SensorCard"
        )

        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            20,
            18,
            20,
            18
        )

        layout.setSpacing(8)

        # Header
        header = QHBoxLayout()

        icon = QLabel()

        icon.setPixmap(
            safe_icon(
                icon_name,
                color=icon_color
            ).pixmap(
                30,
                30
            )
        )

        title_label = QLabel(title)

        title_label.setObjectName(
            "CardTitle"
        )

        header.addWidget(icon)
        header.addSpacing(8)
        header.addWidget(title_label)
        header.addStretch()

        # Main value
        self.value_label = QLabel(value)

        self.value_label.setObjectName(
            "CardValue"
        )

        # Subtitle
        subtitle_label = QLabel(
            subtitle
        )

        subtitle_label.setObjectName(
            "MutedText"
        )

        layout.addLayout(header)
        layout.addSpacing(5)
        layout.addWidget(
            self.value_label
        )
        layout.addWidget(
            subtitle_label
        )


# ============================================================
# STAT CARD
# ============================================================

class StatCard(QFrame):

    def __init__(
        self,
        title,
        value,
        subtitle=""
    ):

        super().__init__()

        self.setObjectName(
            "StatCard"
        )

        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            18,
            15,
            18,
            15
        )

        title_label = QLabel(title)

        title_label.setObjectName(
            "MutedText"
        )

        value_label = QLabel(value)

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
# BAR GRAPH
# ============================================================

class TemperatureBarChart(
    QChartView
):

    def __init__(
        self,
        rows
    ):

        indoor = get_numeric_values(
            rows,
            "indoor_temperature"
        )

        outdoor = get_numeric_values(
            rows,
            "outdoor_temperature"
        )

        indoor_values = [
            min(indoor)
            if indoor
            else 0,

            mean(indoor)
            if indoor
            else 0,

            max(indoor)
            if indoor
            else 0,
        ]

        outdoor_values = [
            min(outdoor)
            if outdoor
            else 0,

            mean(outdoor)
            if outdoor
            else 0,

            max(outdoor)
            if outdoor
            else 0,
        ]

        # Indoor bars
        indoor_set = QBarSet(
            "Indoor"
        )

        indoor_set.append(
            indoor_values
        )

        # Outdoor bars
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

        # X axis
        categories = [
            "Minimum",
            "Average",
            "Maximum"
        ]

        axis_x = QBarCategoryAxis()

        axis_x.append(
            categories
        )

        chart.addAxis(
            axis_x,
            Qt.AlignBottom
        )

        series.attachAxis(
            axis_x
        )

        # Y axis
        maximum = max(
            indoor_values
            + outdoor_values
            + [30]
        )

        axis_y = QValueAxis()

        axis_y.setRange(
            0,
            maximum + 5
        )

        axis_y.setTitleText(
            "Temperature (°C)"
        )

        chart.addAxis(
            axis_y,
            Qt.AlignLeft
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
        self
    ):

        super().__init__()

        self.setWindowTitle(
            "Environmental Monitoring System"
        )

        self.resize(
            1320,
            820
        )

        self.setMinimumSize(
            1050,
            650
        )

        self.load_data()

        self.build_ui()

        self.start_clock()


    # ========================================================
    # LOAD DATA
    # ========================================================

    def load_data(
        self
    ):

        (
            self.rows,
            self.data_source,
            self.data_message

        ) = load_environment_data(
            SAMPLE_FILE
        )


    # ========================================================
    # MAIN UI
    # ========================================================

    def build_ui(
        self
    ):

        root = QWidget()

        root_layout = QHBoxLayout(
            root
        )

        root_layout.setContentsMargins(
            0,
            0,
            0,
            0
        )

        root_layout.setSpacing(
            0
        )

        # Sidebar
        root_layout.addWidget(
            self.create_sidebar()
        )

        # Right side
        right = QWidget()

        right_layout = QVBoxLayout(
            right
        )

        right_layout.setContentsMargins(
            28,
            20,
            28,
            24
        )

        # ====================================================
        # HEADER
        # ====================================================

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

        # ====================================================
        # PAGES
        # ====================================================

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
            1
        )

        self.setCentralWidget(
            root
        )

        self.apply_style()


    # ========================================================
    # SIDEBAR
    # ========================================================

    def create_sidebar(
        self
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
            20
        )

        # Logo
        logo_row = QHBoxLayout()

        logo = QLabel()

        logo.setPixmap(
            safe_icon(
                "fa5s.leaf",
                color="white"
            ).pixmap(
                32,
                32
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

        # Navigation
        navigation = [
            (
                "fa5s.home",
                "Dashboard"
            ),
            (
                "fa5s.chart-bar",
                "Analytics"
            ),
            (
                "fa5s.history",
                "History"
            ),
            (
                "fa5s.cloud-sun",
                "Weather"
            ),
            (
                # Safer than the unsupported USB icon
                "fa5s.cog",
                "Device Setup"
            ),
        ]

        self.buttons = []

        for index, (
            icon_name,
            text
        ) in enumerate(
            navigation
        ):

            button = QPushButton(
                safe_icon(
                    icon_name,
                    color="#D7E7DF"
                ),
                text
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
                self.change_page(i)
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
            "Client Application\nPrototype v0.3"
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
        index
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
        description
    ):

        page = QWidget()

        layout = QVBoxLayout(
            page
        )

        layout.setContentsMargins(
            0,
            0,
            0,
            0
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
            layout
        )


    # ========================================================
    # DASHBOARD
    # ========================================================

    def create_dashboard(
        self
    ):

        (
            page,
            layout

        ) = self.page_layout(
            "Environmental Overview",
            "Live indoor and outdoor monitoring"
        )

        # ====================================================
        # HERO
        # ====================================================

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
            20
        )

        weather_icon = QLabel()

        weather_icon.setPixmap(
            safe_icon(
                "fa5s.cloud-sun",
                color="#DB8D2B"
            ).pixmap(
                60,
                60
            )
        )

        hero_layout.addWidget(
            weather_icon
        )

        text = QVBoxLayout()

        title = QLabel(
            "Outdoor Conditions Now"
        )

        title.setObjectName(
            "HeroTitle"
        )

        value = QLabel(
            format_number(
                latest_value(
                    self.rows,
                    "outdoor_temperature"
                ),
                " °C"
            )
        )

        value.setObjectName(
            "HeroValue"
        )

        humidity = QLabel(
            "SHT31 humidity: "
            +
            format_number(
                latest_value(
                    self.rows,
                    "outdoor_humidity"
                ),
                " %",
                0
            )
        )

        humidity.setObjectName(
            "MutedText"
        )

        text.addWidget(
            title
        )

        text.addWidget(
            value
        )

        text.addWidget(
            humidity
        )

        hero_layout.addLayout(
            text
        )

        hero_layout.addStretch()

        status = QLabel(
            "● SENSOR ONLINE"
        )

        status.setObjectName(
            "OnlineStatus"
        )

        hero_layout.addWidget(
            status
        )

        layout.addWidget(
            hero
        )

        # ====================================================
        # SENSOR CARDS
        # ====================================================

        cards = QGridLayout()

        cards.setSpacing(
            14
        )

        cards.addWidget(
            SensorCard(
                "fa5s.temperature-high",
                "Indoor Temperature",
                format_number(
                    latest_value(
                        self.rows,
                        "indoor_temperature"
                    ),
                    " °C"
                ),
                "SHT31 indoor sensor",
                "#D86448"
            ),
            0,
            0
        )

        cards.addWidget(
            SensorCard(
                "fa5s.tint",
                "Indoor Humidity",
                format_number(
                    latest_value(
                        self.rows,
                        "indoor_humidity"
                    ),
                    " %",
                    0
                ),
                "Relative humidity",
                "#357AB7"
            ),
            0,
            1
        )

        cards.addWidget(
            SensorCard(
                "fa5s.seedling",
                "Outdoor Temperature",
                format_number(
                    latest_value(
                        self.rows,
                        "outdoor_temperature"
                    ),
                    " °C"
                ),
                "SHT31 outdoor sensor",
                "#398A60"
            ),
            0,
            2
        )

        cards.addWidget(
            SensorCard(
                "fa5s.water",
                "Outdoor Humidity",
                format_number(
                    latest_value(
                        self.rows,
                        "outdoor_humidity"
                    ),
                    " %",
                    0
                ),
                "Relative humidity",
                "#3B7FA6"
            ),
            0,
            3
        )

        for column in range(
            4
        ):

            cards.setColumnStretch(
                column,
                1
            )

        layout.addLayout(
            cards
        )

        # ====================================================
        # STATUS CARDS
        # ====================================================

        status_row = QHBoxLayout()

        status_row.addWidget(
            StatCard(
                "System Status",
                "Online",
                "Monitoring active"
            )
        )

        status_row.addWidget(
            StatCard(
                "Recording Interval",
                f"{DEFAULT_INTERVAL_MINUTES} min",
                "Current setting"
            )
        )

        status_row.addWidget(
            StatCard(
                "Data Source",
                self.data_source,
                "Environmental records"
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
        self
    ):

        (
            page,
            layout

        ) = self.page_layout(
            "Analytics",
            "Easy-to-read environmental statistics"
        )

        # Selector
        top = QHBoxLayout()

        top.addWidget(
            QLabel(
                "Time Range:"
            )
        )

        selector = QComboBox()

        selector.addItems(
            [
                "Today",
                "Last 7 Days",
                "Last 30 Days"
            ]
        )

        top.addWidget(
            selector
        )

        top.addStretch()

        layout.addLayout(
            top
        )

        # Chart
        layout.addWidget(
            TemperatureBarChart(
                self.rows
            )
        )

        # Stats
        indoor = get_numeric_values(
            self.rows,
            "indoor_temperature"
        )

        humidity = get_numeric_values(
            self.rows,
            "indoor_humidity"
        )

        statistics = QHBoxLayout()

        statistics.addWidget(
            StatCard(
                "Average Temperature",
                (
                    f"{mean(indoor):.1f} °C"
                    if indoor
                    else "--"
                ),
                "Indoor"
            )
        )

        statistics.addWidget(
            StatCard(
                "Maximum Temperature",
                (
                    f"{max(indoor):.1f} °C"
                    if indoor
                    else "--"
                ),
                "Indoor"
            )
        )

        statistics.addWidget(
            StatCard(
                "Minimum Temperature",
                (
                    f"{min(indoor):.1f} °C"
                    if indoor
                    else "--"
                ),
                "Indoor"
            )
        )

        statistics.addWidget(
            StatCard(
                "Average Humidity",
                (
                    f"{mean(humidity):.0f} %"
                    if humidity
                    else "--"
                ),
                "Indoor"
            )
        )

        layout.addLayout(
            statistics
        )

        layout.addStretch()

        return page


    # ========================================================
    # HISTORY
    # ========================================================

    def create_history(
        self
    ):

        (
            page,
            layout

        ) = self.page_layout(
            "History",
            "Recent environmental records"
        )

        display_rows = list(
            reversed(
                self.rows[
                    -50:
                ]
            )
        )

        keys = [
            (
                "timestamp",
                "Timestamp"
            ),
            (
                "indoor_temperature",
                "Indoor °C"
            ),
            (
                "indoor_humidity",
                "Indoor RH"
            ),
            (
                "outdoor_temperature",
                "Outdoor °C"
            ),
            (
                "outdoor_humidity",
                "Outdoor RH"
            ),
            (
                "outdoor_status",
                "Status"
            ),
        ]

        table = QTableWidget(
            len(
                display_rows
            ),
            len(
                keys
            )
        )

        table.setHorizontalHeaderLabels(
            [
                label
                for _,
                label
                in keys
            ]
        )

        table.verticalHeader().setVisible(
            False
        )

        table.setAlternatingRowColors(
            True
        )

        for (
            row_index,
            row

        ) in enumerate(
            display_rows
        ):

            for (
                column_index,
                (
                    key,
                    _
                )

            ) in enumerate(
                keys
            ):

                value = row.get(
                    key,
                    ""
                )

                table.setItem(
                    row_index,
                    column_index,
                    QTableWidgetItem(
                        str(value)
                    )
                )

        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        layout.addWidget(
            table
        )

        return page


    # ========================================================
    # WEATHER
    # ========================================================

    def create_weather(
        self
    ):

        (
            page,
            layout

        ) = self.page_layout(
            "Local Weather",
            "Public weather for the monitoring location"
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
            25
        )

        icon = QLabel()

        icon.setPixmap(
            safe_icon(
                "fa5s.cloud-sun",
                color="#DB8D2B"
            ).pixmap(
                80,
                80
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
        self
    ):

        (
            page,
            layout

        ) = self.page_layout(
            "Device Setup",
            "Configure ESP32 without opening Arduino code"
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
            25
        )

        form.setSpacing(
            15
        )

        # Device selector
        self.device_selector = QComboBox()

        self.device_selector.addItems(
            [
                "Indoor ESP32",
                "Outdoor ESP32"
            ]
        )

        # Wi-Fi
        self.wifi_name = QLineEdit()

        self.wifi_name.setPlaceholderText(
            "Type Wi-Fi network name"
        )

        # Password
        self.wifi_password = QLineEdit()

        self.wifi_password.setPlaceholderText(
            "Type Wi-Fi password"
        )

        self.wifi_password.setEchoMode(
            QLineEdit.Password
        )

        # Interval
        self.interval = QSpinBox()

        self.interval.setRange(
            1,
            1440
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
            0
        )

        form.addWidget(
            self.device_selector,
            0,
            1
        )

        form.addWidget(
            QLabel(
                "Wi-Fi Name"
            ),
            1,
            0
        )

        form.addWidget(
            self.wifi_name,
            1,
            1
        )

        form.addWidget(
            QLabel(
                "Wi-Fi Password"
            ),
            2,
            0
        )

        form.addWidget(
            self.wifi_password,
            2,
            1
        )

        form.addWidget(
            QLabel(
                "Update Interval"
            ),
            3,
            0
        )

        form.addWidget(
            self.interval,
            3,
            1
        )

        # Prepare configuration
        prepare = QPushButton(
            safe_icon(
                "fa5s.check",
                color="white"
            ),
            "Prepare Configuration"
        )

        prepare.setObjectName(
            "PrimaryButton"
        )

        prepare.clicked.connect(
            self.prepare_configuration
        )

        form.addWidget(
            prepare,
            4,
            1
        )

        # Future upload button
        install = QPushButton(
            safe_icon(
                "fa5s.cog",
                color="#7C8983"
            ),
            "Install to ESP32"
        )

        install.setEnabled(
            False
        )

        form.addWidget(
            install,
            5,
            1
        )

        layout.addWidget(
            card
        )

        explanation = QLabel(
            "Final client workflow:\n\n"
            "1. Connect ESP32 using USB.\n"
            "2. Select Indoor or Outdoor ESP32.\n"
            "3. Type Wi-Fi name and password.\n"
            "4. Select the update interval.\n"
            "5. Click Install.\n\n"
            "The client will not need Arduino IDE "
            "or access to the source code."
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

        return page


    # ========================================================
    # PREPARE CONFIGURATION
    # ========================================================

    def prepare_configuration(
        self
    ):

        wifi = (
            self.wifi_name
            .text()
            .strip()
        )

        if not wifi:

            QMessageBox.warning(
                self,
                "Wi-Fi Required",
                "Please enter the Wi-Fi network name."
            )

            return

        device = (
            self.device_selector
            .currentText()
        )

        QMessageBox.information(
            self,
            "Configuration Prepared",
            f"Device: {device}\n"
            f"Wi-Fi: {wifi}\n"
            f"Interval: {self.interval.value()} minutes\n\n"
            "The software configuration is ready.\n\n"
            "Actual USB transfer will be connected "
            "during the ESP32 hardware stage."
        )


    # ========================================================
    # CLOCK
    # ========================================================

    def start_clock(
        self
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
        self
    ):

        now = datetime.now()

        self.clock_label.setText(
            now.strftime(
                "%I:%M:%S %p\n"
                "%A, %B %d, %Y"
            )
        )


    # ========================================================
    # STYLE
    # ========================================================

    def apply_style(
        self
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

            /* ----------------------------------------------
               SIDEBAR
            ---------------------------------------------- */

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

            /* ----------------------------------------------
               HEADER
            ---------------------------------------------- */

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

            /* ----------------------------------------------
               CARDS
            ---------------------------------------------- */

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

            /* ----------------------------------------------
               INPUTS
            ---------------------------------------------- */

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

            /* ----------------------------------------------
               BUTTONS
            ---------------------------------------------- */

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

            /* ----------------------------------------------
               TABLE
            ---------------------------------------------- */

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

    app = QApplication(
        sys.argv
    )

    window = EnvironmentalMonitor()

    window.show()

    sys.exit(
        app.exec()
    )