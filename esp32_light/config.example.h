// Template: copy to config.h (set_wifi.sh does it) and edit that. config.h is not committed.

// The phone hotspot only (school: the school Wi-Fi blocks MQTT). Must be 2.4 GHz:
// turn on "Extend compatibility" on the Pixel.
#define WIFI_SSID     "Pixel 9 F.G."
#define WIFI_PASSWORD "your-wifi-password"

// The laptop's IP on the hotspot (the broker). If ./broker.sh start prints a different
// one, change it here and upload again.
#define MQTT_HOST     "10.27.119.46"
#define MQTT_PORT     1883

// External red LED on GPIO 23 (via a 220 Ω resistor to the long leg, short leg to GND).
// GPIO 23 has no special role at boot, so the LED can't interfere with uploading.
#define LED_PIN       23
