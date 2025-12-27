#include <Wire.h>
#include <MPU9250.h>
#include <ESP8266WiFi.h>
#include <PubSubClient.h>

MPU9250 mpu;
float alpha = 0.3;
float filtered_ax = 0, filtered_ay = 0, filtered_az = 0;

const char* wifi_ssid = "vivo Y35";
const char* wifi_password = "hello1981";

const char* mqtt_servers[] = {
  "broker.hivemq.com",   
  "test.mosquitto.org", 
  "broker.emqx.io"
};
int current_server = 0;
const int mqtt_port = 1883;
const char* mqtt_topic = "vibration/Markrar";

char mqtt_client_id[30];
WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);

unsigned long lastSendTime = 0;
const unsigned long SEND_INTERVAL = 20;
unsigned long lastReconnectAttempt = 0;
const unsigned long RECONNECT_INTERVAL = 10000;
unsigned long lastPingTime = 0;
const unsigned long PING_INTERVAL = 30000;

void setup() {
  Serial.begin(115200);
  delay(1000);


  Wire.begin();
  Wire.setClock(400000);
  delay(100);
  
  if (!mpu.setup(0x68)) {
    Serial.println("MPU-9250 not found");
    while(1);
  }
  Serial.println("MPU-9250 ready");
  
  WiFi.begin(wifi_ssid, wifi_password);
  WiFi.setAutoReconnect(true);
  WiFi.persistent(true);
  
  int attempts = 0;
  unsigned long wifiStart = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - wifiStart < 10000) { 
    delay(100);
    Serial.print(".");
  }

if (WiFi.status() != WL_CONNECTED) {
  Serial.println("Could not connect within 10 seconds");
  return;
  }
  
  Serial.println("Wi-Fi connected!");
  Serial.print("IP: ");
  Serial.println(WiFi.localIP());
  
  Serial.print("Checking internet... ");
  WiFiClient testClient;
  testClient.setTimeout(5000);
  
  if (testClient.connect("8.8.8.8", 53)) { 
    Serial.println("OK");
    testClient.stop();
  } else {
    Serial.println("FAILED");
  }

  uint8_t mac[6];
  WiFi.macAddress(mac);
  sprintf(mqtt_client_id, "ESP_%02X%02X%02X", mac[3], mac[4], mac[5]);
  Serial.print("MQTT Client ID: ");
  Serial.println(mqtt_client_id);
  
  mqttClient.setServer(mqtt_servers[current_server], mqtt_port);
  mqttClient.setBufferSize(512); 
  mqttClient.setKeepAlive(60); 
  mqttClient.setSocketTimeout(10);
  
  connectToMQTT();
}

void loop() {

  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("Lost Wi-Fi connection");
    delay(1000);
    return;
  }
  
  if (!mqttClient.connected()) {
    unsigned long now = millis();
    if (now - lastReconnectAttempt > RECONNECT_INTERVAL) {
      lastReconnectAttempt = now;
      connectToMQTT();
    }
  } else {
    mqttClient.loop();
    
    unsigned long now = millis();
    if (now - lastPingTime > PING_INTERVAL) {
      lastPingTime = now;
      if (!mqttClient.publish("ping/test", "ping")) {
        Serial.println("Ping failed, possible connection loss");
        mqttClient.disconnect();
      }
    }
  }
  
  // Read sensor data
  if (mpu.update()) {
    filtered_ax = alpha * mpu.getAccX() + (1 - alpha) * filtered_ax;
    filtered_ay = alpha * mpu.getAccY() + (1 - alpha) * filtered_ay;
    filtered_az = alpha * mpu.getAccZ() + (1 - alpha) * filtered_az;
    
    
    static unsigned long lastPrint = 0;
    if (millis() - lastPrint > 2000) { 
      lastPrint = millis();
      Serial.printf("Data: X=%.3f Y=%.3f Z=%.3f\n", 
                    filtered_ax, filtered_ay, filtered_az);
    }
  
  }
  
  // Send data via MQTT
  if (mqttClient.connected() && (millis() - lastSendTime >= SEND_INTERVAL)) {
    lastSendTime = millis();
    
    char payload[30];
    sprintf(payload, "%.3f,%.3f,%.3f", filtered_ax, filtered_ay, filtered_az);
    
    if (mqttClient.publish(mqtt_topic, payload)) {
      static unsigned long lastSuccess = 0;
      
      if (millis() - lastSuccess > 10000) {
        lastSuccess = millis();
        Serial.println("Data is being sent");
      }
      
    } else {
      Serial.println("Send error (buffer?)");
      delay(100);
    }
  }
  
  delay(1);
}

void connectToMQTT() {
  Serial.println("CONNECTING TO MQTT");
  Serial.print("Broker: ");
  Serial.println(mqtt_servers[current_server]);
  Serial.print("Port: ");
  Serial.println(mqtt_port);
  Serial.print("Client: ");
  Serial.println(mqtt_client_id);
  Serial.print("Wi-Fi status: ");
  Serial.println(WiFi.status() == WL_CONNECTED ? "OK" : "NO");
  
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("Connect to Wi-Fi first!");
    return;
  }
  
  Serial.print("Connecting... ");
  unsigned long startTime = millis();
  
  bool connected = mqttClient.connect(mqtt_client_id);
  
  if (connected) {
    Serial.print("SUCCESS! (");
    Serial.print(millis() - startTime);
    Serial.println("ms)");
    Serial.println("Subscribing to topic...");
    
    mqttClient.subscribe(mqtt_topic);
    
    mqttClient.publish(mqtt_topic, "START");
    
  } else {
    Serial.print("ERROR: ");
    int state = mqttClient.state();
    Serial.println(state);
 
    switch(state) {
      case -4: Serial.println("Connection broken"); break;
      case -3: Serial.println("Server not found"); break;
      case -2: Serial.println("Connection refused"); break;
      case -1: Serial.println("Timeout"); break;
      default: Serial.print("MQTT code: "); Serial.println(state); break;
    }
    
    // Try next broker in the list
    current_server = (current_server + 1) % 3;
    Serial.print("Trying broker: ");
    Serial.println(mqtt_servers[current_server]);
    mqttClient.setServer(mqtt_servers[current_server], mqtt_port);
    
    delay(2000);
  }
}







