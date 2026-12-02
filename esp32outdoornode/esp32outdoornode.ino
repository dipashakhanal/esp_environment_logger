#include <WiFi.h>
#include <PubSubClient.h>
#include <Wire.h>
#include <Adafruit_SHT31.h>
#include <math.h>
#include <Preferences.h>
#include "secrets.h"


const char* MQTT_SERVER =
  "broker.hivemq.com";


const uint16_t MQTT_PORT =
  1883;


const char* TOPIC_OUTDOOR_TEMP =
  "envmon_2026_A9F3/outdoor/temperature";


const char* TOPIC_OUTDOOR_HUM =
  "envmon_2026_A9F3/outdoor/humidity";


const char* TOPIC_OUTDOOR_STATUS =
  "envmon_2026_A9F3/outdoor/status";



const uint8_t I2C_SDA_PIN =
  32;


const uint8_t I2C_SCL_PIN =
  33;



const uint8_t SHT31_ADDRESS_PRIMARY =
  0x44;


const uint8_t SHT31_ADDRESS_SECONDARY =
  0x45;



const unsigned long SENSOR_INTERVAL_MS =
  15UL * 60UL * 1000UL;


const unsigned long WIFI_RETRY_INTERVAL_MS =
  10UL * 1000UL;


const unsigned long MQTT_RETRY_INTERVAL_MS =
  5UL * 1000UL;


const unsigned long SHT31_RETRY_INTERVAL_MS =
  10UL * 1000UL;



WiFiClient wifiClient;


PubSubClient mqttClient(
  wifiClient
);


Adafruit_SHT31 outdoorSHT31 =
  Adafruit_SHT31();



Preferences configPreferences;


String configuredSSID =
  "";


String configuredPassword =
  "";


const unsigned long DEFAULT_CONFIG_INTERVAL_MINUTES =
  15UL;


unsigned long configuredIntervalMinutes =
  DEFAULT_CONFIG_INTERVAL_MINUTES;


unsigned long configuredIntervalMs =
  SENSOR_INTERVAL_MS;


String pendingSSID =
  "";


String pendingPassword =
  "";


unsigned long pendingIntervalMinutes =
  DEFAULT_CONFIG_INTERVAL_MINUTES;


bool configSessionActive =
  false;



bool sht31Ready =
  false;


uint8_t activeSHT31Address =
  0;


unsigned long lastSensorTime =
  0;


unsigned long lastWiFiAttempt =
  0;


unsigned long lastMQTTAttempt =
  0;


unsigned long lastSHT31Attempt =
  0;



// ============================================================
// CLIENT USB CONFIGURATION
// ============================================================

void loadSavedConfiguration() {

  configPreferences.begin(
    "envmon",
    true
  );


  configuredSSID =
    configPreferences.getString(
      "ssid",
      String(WIFI_SSID)
    );


  configuredPassword =
    configPreferences.getString(
      "password",
      String(WIFI_PASSWORD)
    );


  configuredIntervalMinutes =
    configPreferences.getUInt(
      "interval",
      DEFAULT_CONFIG_INTERVAL_MINUTES
    );


  configPreferences.end();


  if (
    configuredSSID.length() == 0
  ) {

    configuredSSID =
      String(WIFI_SSID);
  }


  if (
    configuredIntervalMinutes < 1UL ||
    configuredIntervalMinutes > 1440UL
  ) {

    configuredIntervalMinutes =
      DEFAULT_CONFIG_INTERVAL_MINUTES;
  }


  configuredIntervalMs =
    configuredIntervalMinutes *
    60UL *
    1000UL;


  Serial.println(
    "Saved configuration loaded."
  );


  Serial.print(
    "Wi-Fi SSID: "
  );


  Serial.println(
    configuredSSID
  );


  Serial.print(
    "Update interval: "
  );


  Serial.print(
    configuredIntervalMinutes
  );


  Serial.println(
    " minute(s)"
  );
}



void beginConfigurationSession() {

  pendingSSID =
    configuredSSID;


  pendingPassword =
    configuredPassword;


  pendingIntervalMinutes =
    configuredIntervalMinutes;


  configSessionActive =
    true;


  Serial.println(
    "CONFIG_READY"
  );
}



void ensureConfigurationSession() {

  if (
    !configSessionActive
  ) {

    beginConfigurationSession();
  }
}



void saveConfiguration() {

  if (
    pendingSSID.length() == 0 ||
    pendingSSID.length() > 32
  ) {

    Serial.println(
      "CONFIG_ERROR:INVALID_SSID"
    );


    return;
  }


  if (
    pendingPassword.length() > 64
  ) {

    Serial.println(
      "CONFIG_ERROR:INVALID_PASSWORD"
    );


    return;
  }


  if (
    pendingIntervalMinutes < 1UL ||
    pendingIntervalMinutes > 1440UL
  ) {

    Serial.println(
      "CONFIG_ERROR:INVALID_INTERVAL"
    );


    return;
  }


  configPreferences.begin(
    "envmon",
    false
  );


  bool ssidSaved =
    configPreferences.putString(
      "ssid",
      pendingSSID
    ) > 0;


  bool passwordSaved =
    configPreferences.putString(
      "password",
      pendingPassword
    ) > 0;


  bool intervalSaved =
    configPreferences.putUInt(
      "interval",
      pendingIntervalMinutes
    ) > 0;


  configPreferences.end();


  if (
    !ssidSaved ||
    !passwordSaved ||
    !intervalSaved
  ) {

    Serial.println(
      "CONFIG_ERROR:SAVE_FAILED"
    );


    return;
  }


  Serial.println(
    "CONFIG_SAVED"
  );


  Serial.println(
    "Restarting ESP32 with new settings..."
  );


  delay(
    800
  );


  ESP.restart();
}



void resetConfiguration() {

  configPreferences.begin(
    "envmon",
    false
  );


  configPreferences.clear();


  configPreferences.end();


  Serial.println(
    "CONFIG_RESET_OK"
  );


  Serial.println(
    "Restarting ESP32 with fallback settings..."
  );


  delay(
    800
  );


  ESP.restart();
}



void printConfigurationStatus() {

  Serial.println(
    "CONFIG_STATUS_BEGIN"
  );


  Serial.print(
    "SSID="
  );


  Serial.println(
    configuredSSID
  );


  Serial.print(
    "INTERVAL="
  );


  Serial.println(
    configuredIntervalMinutes
  );


  Serial.println(
    "PASSWORD=HIDDEN"
  );


  Serial.println(
    "CONFIG_STATUS_END"
  );
}



void handleUSBConfiguration() {

  while (
    Serial.available() > 0
  ) {

    String command =
      Serial.readStringUntil(
        '\n'
      );


    command.trim();


    if (
      command.length() == 0
    ) {

      continue;
    }


    if (
      command.equalsIgnoreCase(
        "CONFIG_BEGIN"
      )
    ) {

      beginConfigurationSession();


      continue;
    }


    if (
      command.equalsIgnoreCase(
        "CONFIG_STATUS"
      )
    ) {

      printConfigurationStatus();


      continue;
    }


    if (
      command.equalsIgnoreCase(
        "CONFIG_CANCEL"
      )
    ) {

      configSessionActive =
        false;


      pendingSSID =
        "";


      pendingPassword =
        "";


      pendingIntervalMinutes =
        configuredIntervalMinutes;


      Serial.println(
        "CONFIG_CANCELLED"
      );


      continue;
    }


    if (
      command.equalsIgnoreCase(
        "CONFIG_RESET"
      )
    ) {

      resetConfiguration();


      return;
    }


    if (
      command.startsWith(
        "SSID="
      )
    ) {

      ensureConfigurationSession();


      pendingSSID =
        command.substring(
          5
        );


      if (
        pendingSSID.length() == 0 ||
        pendingSSID.length() > 32
      ) {

        Serial.println(
          "CONFIG_ERROR:INVALID_SSID"
        );

      }

      else {

        Serial.println(
          "SSID_OK"
        );

      }


      continue;
    }


    if (
      command.startsWith(
        "PASSWORD="
      )
    ) {

      ensureConfigurationSession();


      pendingPassword =
        command.substring(
          9
        );


      if (
        pendingPassword.length() > 64
      ) {

        Serial.println(
          "CONFIG_ERROR:INVALID_PASSWORD"
        );

      }

      else {

        Serial.println(
          "PASSWORD_OK"
        );

      }


      continue;
    }


    if (
      command.startsWith(
        "INTERVAL="
      )
    ) {

      ensureConfigurationSession();


      String intervalText =
        command.substring(
          9
        );


      intervalText.trim();


      unsigned long intervalValue =
        intervalText.toInt();


      if (
        intervalValue < 1UL ||
        intervalValue > 1440UL
      ) {

        Serial.println(
          "CONFIG_ERROR:INVALID_INTERVAL"
        );

      }

      else {

        pendingIntervalMinutes =
          intervalValue;


        Serial.println(
          "INTERVAL_OK"
        );

      }


      continue;
    }


    if (
      command.equalsIgnoreCase(
        "CONFIG_SAVE"
      )
    ) {

      ensureConfigurationSession();


      saveConfiguration();


      return;
    }


    Serial.println(
      "CONFIG_ERROR:UNKNOWN_COMMAND"
    );
  }
}



// ============================================================
// I2C SCAN
// ============================================================

void scanI2CBus() {

  Serial.println();


  Serial.println(
    "-------------------------------"
  );


  Serial.println(
    "I2C SCAN"
  );


  Serial.println(
    "-------------------------------"
  );


  int devicesFound =
    0;


  for (
    uint8_t address = 1;
    address < 127;
    address++
  ) {

    Wire.beginTransmission(
      address
    );


    uint8_t error =
      Wire.endTransmission();


    if (
      error == 0
    ) {

      Serial.print(
        "I2C device found at 0x"
      );


      if (
        address < 16
      ) {

        Serial.print(
          "0"
        );
      }


      Serial.println(
        address,
        HEX
      );


      devicesFound++;
    }
  }


  if (
    devicesFound == 0
  ) {

    Serial.println(
      "NO I2C DEVICES FOUND."
    );


    Serial.println(
      "Check:"
    );


    Serial.println(
      "VCC -> 3.3V"
    );


    Serial.println(
      "GND -> GND"
    );


    Serial.println(
      "SDA -> GPIO32"
    );


    Serial.println(
      "SCL -> GPIO33"
    );

  }

  else {

    Serial.print(
      "Total I2C devices found: "
    );


    Serial.println(
      devicesFound
    );

  }


  Serial.println(
    "-----------------------------"
  );
}



// ============================================================
// SHT31
// ============================================================

bool initializeSHT31() {

  lastSHT31Attempt =
    millis();


  Serial.println();


  Serial.println(
    "Checking outdoor SHT31..."
  );


  if (
    outdoorSHT31.begin(
      SHT31_ADDRESS_PRIMARY
    )
  ) {

    sht31Ready =
      true;


    activeSHT31Address =
      SHT31_ADDRESS_PRIMARY;


    Serial.println(
      "SHT31 detected at 0x44."
    );


    return true;
  }


  Serial.println(
    "No SHT31 at 0x44."
  );


  Serial.println(
    "Trying 0x45..."
  );


  if (
    outdoorSHT31.begin(
      SHT31_ADDRESS_SECONDARY
    )
  ) {

    sht31Ready =
      true;


    activeSHT31Address =
      SHT31_ADDRESS_SECONDARY;


    Serial.println(
      "SHT31 detected at 0x45."
    );


    return true;
  }


  sht31Ready =
    false;


  activeSHT31Address =
    0;


  Serial.println(
    "OUTDOOR SHT31 NOT DETECTED."
  );


  Serial.println(
    "Running I2C scanner..."
  );


  scanI2CBus();


  return false;
}



bool readOutdoorSensor(
  float& temperature,
  float& humidity
) {

  if (
    !sht31Ready
  ) {

    return false;
  }


  temperature =
    outdoorSHT31.readTemperature();


  humidity =
    outdoorSHT31.readHumidity();


  if (
    !isfinite(temperature) ||
    !isfinite(humidity) ||

    temperature < -40.0f ||
    temperature > 125.0f ||

    humidity < 0.0f ||
    humidity > 100.0f
  ) {

    Serial.println(
      "Invalid SHT31 reading."
    );


    Serial.println(
      "SHT31 will be reinitialized."
    );


    sht31Ready =
      false;


    activeSHT31Address =
      0;


    return false;
  }


  return true;
}



// ============================================================
// WIFI
// ============================================================

void startWiFi() {

  Serial.println();


  Serial.print(
    "Connecting to Wi-Fi: "
  );


  Serial.println(
    configuredSSID
  );


  WiFi.mode(
    WIFI_STA
  );


  WiFi.setSleep(
    false
  );


  WiFi.setAutoReconnect(
    true
  );


  WiFi.begin(
    configuredSSID.c_str(),
    configuredPassword.c_str()
  );


  lastWiFiAttempt =
    millis();
}



void maintainWiFi() {

  if (
    WiFi.status() ==
    WL_CONNECTED
  ) {

    return;
  }


  unsigned long now =
    millis();


  if (
    lastWiFiAttempt == 0 ||

    now - lastWiFiAttempt >=
      WIFI_RETRY_INTERVAL_MS
  ) {

    Serial.println(
      "Wi-Fi disconnected."
    );


    Serial.println(
      "Retrying..."
    );


    WiFi.disconnect();


    startWiFi();
  }
}



// ============================================================
// MQTT
// ============================================================

void publishOnlineStatus() {

  if (
    !mqttClient.connected()
  ) {

    return;
  }


  bool success =
    mqttClient.publish(
      TOPIC_OUTDOOR_STATUS,
      "ONLINE",
      true
    );


  Serial.print(
    "Outdoor ONLINE status: "
  );


  Serial.println(
    success
      ? "OK"
      : "FAILED"
  );
}



void clearOldRetainedValues() {

  mqttClient.publish(
    TOPIC_OUTDOOR_TEMP,
    "",
    true
  );


  mqttClient.publish(
    TOPIC_OUTDOOR_HUM,
    "",
    true
  );
}



void maintainMQTT() {

  if (
    WiFi.status() !=
    WL_CONNECTED
  ) {

    return;
  }


  if (
    mqttClient.connected()
  ) {

    mqttClient.loop();


    return;
  }


  unsigned long now =
    millis();


  if (
    lastMQTTAttempt != 0 &&

    now - lastMQTTAttempt <
      MQTT_RETRY_INTERVAL_MS
  ) {

    return;
  }


  lastMQTTAttempt =
    now;


  String clientID =
    "ESP32OutdoorNode-";


  clientID +=
    String(
      (uint32_t)
      ESP.getEfuseMac(),
      HEX
    );


  Serial.print(
    "Connecting to MQTT..."
  );


  bool connected =
    mqttClient.connect(
      clientID.c_str(),
      TOPIC_OUTDOOR_STATUS,
      0,
      true,
      "OFFLINE"
    );


  if (
    connected
  ) {

    Serial.println(
      "CONNECTED"
    );


    publishOnlineStatus();

  }

  else {

    Serial.print(
      "FAILED. MQTT state = "
    );


    Serial.println(
      mqttClient.state()
    );

  }
}



// ============================================================
// PUBLISH OUTDOOR SENSOR
// ============================================================

void publishOutdoorReading() {

  if (
    !mqttClient.connected()
  ) {

    return;
  }


  float temperature =
    NAN;


  float humidity =
    NAN;


  if (
    !readOutdoorSensor(
      temperature,
      humidity
    )
  ) {

    Serial.println(
      "Sensor unavailable."
    );


    Serial.println(
      "Outdoor reading NOT published."
    );


    return;
  }


  char temperatureText[16];


  char humidityText[16];


  dtostrf(
    temperature,
    0,
    2,
    temperatureText
  );


  dtostrf(
    humidity,
    0,
    2,
    humidityText
  );


  bool tempOK =
    mqttClient.publish(
      TOPIC_OUTDOOR_TEMP,
      temperatureText,
      true
    );


  bool humidityOK =
    mqttClient.publish(
      TOPIC_OUTDOOR_HUM,
      humidityText,
      true
    );


  publishOnlineStatus();


  Serial.println();


  Serial.println(
    "--------------------------------"
  );


  Serial.print(
    "Outdoor Temperature : "
  );


  Serial.print(
    temperature,
    2
  );


  Serial.println(
    " C"
  );


  Serial.print(
    "Outdoor Humidity    : "
  );


  Serial.print(
    humidity,
    2
  );


  Serial.println(
    " %"
  );


  Serial.print(
    "SHT31 Address       : 0x"
  );


  if (
    activeSHT31Address < 16
  ) {

    Serial.print(
      "0"
    );
  }


  Serial.println(
    activeSHT31Address,
    HEX
  );


  Serial.print(
    "Temperature MQTT    : "
  );


  Serial.println(
    tempOK
      ? "OK"
      : "FAILED"
  );


  Serial.print(
    "Humidity MQTT       : "
  );


  Serial.println(
    humidityOK
      ? "OK"
      : "FAILED"
  );
}



// ============================================================
// SETUP
// ============================================================

void setup() {

  Serial.begin(
    115200
  );


  Serial.setTimeout(
    100
  );


  delay(
    1500
  );


  loadSavedConfiguration();


  Serial.println();


  Serial.println(
    "-------------------------------"
  );


  Serial.println(
    " ESP32 OUTDOOR ENVIRONMENT NODE"
  );


  Serial.println(
    " SDA = GPIO32"
  );


  Serial.println(
    " SCL = GPIO33"
  );


  Serial.println(
    "-------------------------------"
  );


  Wire.begin(
    I2C_SDA_PIN,
    I2C_SCL_PIN
  );


  delay(
    500
  );


  scanI2CBus();


  initializeSHT31();


  startWiFi();


  mqttClient.setServer(
    MQTT_SERVER,
    MQTT_PORT
  );


  mqttClient.setKeepAlive(
    15
  );


  mqttClient.setSocketTimeout(
    15
  );


  mqttClient.setBufferSize(
    256
  );


  lastSensorTime =
    millis()
    - configuredIntervalMs;
}



// ============================================================
// LOOP
// ============================================================

void loop() {

  handleUSBConfiguration();


  maintainWiFi();


  maintainMQTT();


  unsigned long now =
    millis();


  if (
    !sht31Ready &&

    (
      lastSHT31Attempt == 0 ||

      now - lastSHT31Attempt >=
      SHT31_RETRY_INTERVAL_MS
    )
  ) {

    initializeSHT31();
  }


  if (
    sht31Ready &&

    mqttClient.connected() &&

    now - lastSensorTime >=
      configuredIntervalMs
  ) {

    lastSensorTime =
      now;


    publishOutdoorReading();
  }


  if (
    mqttClient.connected()
  ) {

    mqttClient.loop();
  }


  delay(
    20
  );
}