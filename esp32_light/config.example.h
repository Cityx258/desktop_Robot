// Template: copy to config.h (set_wifi.sh does it) and edit that. config.h is not committed.

// The phone hotspot only (school: the school Wi-Fi blocks MQTT). Must be 2.4 GHz:
// turn on "Extend compatibility" on the Pixel.
#define WIFI_SSID     "Pixel 9 F.G."
#define WIFI_PASSWORD "your-wifi-password"

// The broker: the laptop's name (its hostname, without .local), looked up every time
// the ESP32 connects, so it keeps working if the laptop's IP on the hotspot changes.
// If the name can't be found, MQTT_HOST is used: the laptop's IP as printed by
// ./broker.sh start.
#define MQTT_HOSTNAME "cityx258Arch"
#define MQTT_HOST     "10.27.119.46"
#define MQTT_PORT     1883

// External red LED on GPIO 23 (via a 220 Ω resistor to the long leg, short leg to GND).
// GPIO 23 has no special role at boot, so the LED can't interfere with uploading.
#define LED_PIN       23
