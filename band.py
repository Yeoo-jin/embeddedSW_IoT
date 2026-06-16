#include <M5StickCPlus.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <WiFiClientSecure.h>
#include <ArduinoJson.h>
#include "time.h"

// ===============================
// WiFi / 서버 설정
// ===============================
const char* ssid = "WIFI_NAME";
const char* password = "WIFI_PASSWORD";
const char* baseUrl = "Server_Base_URL"; // 예: "https://abcd1234.ngrok.io"

const int motorPin = 26;

// ===============================
// 대한민국 표준시 NTP 설정
// ===============================
const char* ntpServer = "pool.ntp.org";
const long gmtOffset_sec = 9 * 3600;
const int daylightOffset_sec = 0;

// ===============================
// 알림 상태 관리 변수
// ===============================
bool last_alert_state = false;
bool is_cleared = false;

// sound_id + detected_at 조합으로 새 알림인지 판단
String last_alert_key = "";

// 횟수 진동이 한 번 실행됐는지 체크
bool vibrationDone = false;

// 홈 화면 갱신 타이머
unsigned long lastHomeUpdate = 0;


// ===============================
// HEX 색상(#RRGGBB)을 M5 화면 색상으로 변환
// ===============================
uint16_t hexToColor565(String hex) {
  if (hex.length() != 7 || hex.charAt(0) != '#') {
    return BLUE;
  }

  long number = strtol(hex.substring(1).c_str(), NULL, 16);

  uint8_t r = (number >> 16) & 0xFF;
  uint8_t g = (number >> 8) & 0xFF;
  uint8_t b = number & 0xFF;

  return M5.Lcd.color565(r, g, b);
}


// ===============================
// 배터리 잔량 계산
// ===============================
int getBatteryLevel() {
  float vbat = M5.Axp.GetVbatData() * 0.0011;
  int level = ((vbat - 3.2) / (4.2 - 3.2)) * 100;

  if (level > 100) level = 100;
  if (level < 0) level = 0;

  return level;
}


// ===============================
// 홈 화면 출력
// ===============================
void drawHomeScreen() {
  RTC_TimeTypeDef TimeStruct;
  M5.Rtc.GetTime(&TimeStruct);

  int batLevel = getBatteryLevel();

  M5.Lcd.startWrite();
  M5.Lcd.fillRect(0, 0, 240, 135, BLACK);

  // 배터리 숫자 표시
  M5.Lcd.setTextDatum(TR_DATUM);
  M5.Lcd.setTextColor(YELLOW, BLACK);
  M5.Lcd.drawString(String(batLevel) + "%", 170, 10, 2);

  // 배터리 아이콘
  M5.Lcd.drawRect(180, 10, 35, 15, WHITE);
  M5.Lcd.fillRect(215, 14, 2, 7, WHITE);

  int barWidth = map(batLevel, 0, 100, 0, 31);
  M5.Lcd.fillRect(182, 12, barWidth, 11, GREEN);

  // 시계
  M5.Lcd.setTextColor(WHITE, BLACK);
  M5.Lcd.setTextSize(1);
  M5.Lcd.setTextDatum(MC_DATUM);

  String hourStr = (TimeStruct.Hours < 10) ? "0" + String(TimeStruct.Hours) : String(TimeStruct.Hours);
  String minStr = (TimeStruct.Minutes < 10) ? "0" + String(TimeStruct.Minutes) : String(TimeStruct.Minutes);

  M5.Lcd.drawString(hourStr + ":" + minStr, 120, 75, 6);

  M5.Lcd.setTextDatum(TL_DATUM);
  M5.Lcd.endWrite();
}


// ===============================
// 인터넷 시간 동기화
// ===============================
void syncTimeFromInternet() {
  configTime(gmtOffset_sec, daylightOffset_sec, ntpServer);

  struct tm timeinfo;

  if (!getLocalTime(&timeinfo)) {
    Serial.println("Failed to obtain time");
    return;
  }

  RTC_TimeTypeDef TimeStruct;
  TimeStruct.Hours = timeinfo.tm_hour;
  TimeStruct.Minutes = timeinfo.tm_min;
  TimeStruct.Seconds = timeinfo.tm_sec;

  M5.Rtc.SetTime(&TimeStruct);

  Serial.println("Time synced successfully!");
}


// ===============================
// setup
// ===============================
void setup() {
  M5.Axp.begin();
  M5.Lcd.begin();
  M5.Lcd.setRotation(3);

  pinMode(motorPin, OUTPUT);
  digitalWrite(motorPin, LOW);

  M5.Lcd.fillScreen(BLACK);

  Serial.begin(115200);
  delay(500);

  M5.Lcd.setTextSize(2);
  M5.Lcd.setCursor(10, 40);
  M5.Lcd.println("WiFi Connecting...");

  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.println("WiFi Connected");

  M5.Lcd.fillScreen(BLACK);
  M5.Lcd.setCursor(10, 40);
  M5.Lcd.println("Syncing Time...");

  syncTimeFromInternet();

  M5.Lcd.fillScreen(BLACK);
  drawHomeScreen();
}


// ===============================
// loop
// ===============================
void loop() {
  M5.update();

  // 버튼 A 누르면 현재 알림 확인 완료
  if (M5.BtnA.wasPressed()) {
    clearScreenToPureBlack();
  }

  // 2초마다 서버 알림 확인
  static unsigned long lastCheck = 0;

  if (millis() - lastCheck > 2000) {
    checkAlert();
    lastCheck = millis();
  }

  // 알림이 없거나 사용자가 알림을 끈 상태면 홈 화면 갱신
  if (!last_alert_state || is_cleared) {
    if (millis() - lastHomeUpdate > 1000) {
      drawHomeScreen();
      lastHomeUpdate = millis();
    }
  }
}


// ===============================
// 서버에서 현재 알림 확인
// ===============================
void checkAlert() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi disconnected");
    return;
  }

  WiFiClientSecure client;
  client.setInsecure();

  HTTPClient http;

  if (http.begin(client, String(baseUrl) + "/alert")) {
    http.addHeader("ngrok-skip-browser-warning", "true");

    int httpCode = http.GET();

    if (httpCode == 200) {
      String payload = http.getString();

      StaticJsonDocument<2048> doc;
      DeserializationError error = deserializeJson(doc, payload);

      if (error) {
        Serial.println("JSON parse failed");
        http.end();
        return;
      }

      bool has_alert = doc["has_alert"] | false;
      String priority = doc["priority"] | "LOW";

      if (has_alert) {
        int soundId = doc["sound_id"] | 0;
        const char* detectedAt = doc["detected_at"] | "";

        String alertKey = String(soundId) + "_" + String(detectedAt);

        // 새 알림이면 진동 상태 초기화
        if (alertKey != last_alert_key) {
          is_cleared = false;
          vibrationDone = false;
          last_alert_key = alertKey;

          Serial.println("New alert received");
          Serial.println(alertKey);
        }

        if (!is_cleared) {
          drawAlertByPriority(priority, doc);

          int vibrationCount = doc["band_response"]["vibration_count"] | getDefaultVibrationCount(priority);

          Serial.print("Priority: ");
          Serial.println(priority);

          Serial.print("Vibration Count: ");
          Serial.println(vibrationCount);

          triggerVibrationByCount(priority, vibrationCount);
        }
      }
      else {
        // 서버에 알림이 없으면 대기 상태로 초기화
        is_cleared = false;
        vibrationDone = false;
        last_alert_key = "";

        digitalWrite(motorPin, LOW);
      }

      last_alert_state = has_alert;
    }
    else {
      Serial.print("HTTP Error: ");
      Serial.println(httpCode);
    }

    http.end();
  }
}


// ===============================
// 알림 화면 출력
// ===============================
void drawAlertByPriority(String priority, JsonDocument& doc) {
  uint16_t bgColor;

  // 서버에서 넘어온 사용자 지정 색상 사용
  String colorHex = doc["band_response"]["display_color_hex"] | "";

  if (colorHex.length() == 7) {
    bgColor = hexToColor565(colorHex);
  }
  else if (priority == "HIGH") {
    bgColor = RED;
  }
  else if (priority == "MEDIUM") {
    bgColor = ORANGE;
  }
  else {
    bgColor = BLUE;
  }

  M5.Lcd.fillScreen(bgColor);

  M5.Lcd.setTextColor(WHITE);
  M5.Lcd.setTextSize(3);
  M5.Lcd.setCursor(10, 10);
  M5.Lcd.printf("!!%s!!", priority.c_str());

  M5.Lcd.setTextSize(2);

  M5.Lcd.setCursor(10, 50);
  String msg = doc["band_response"]["display_message"] | "Check It";
  M5.Lcd.printf("Msg: %s", msg.c_str());

  M5.Lcd.setCursor(10, 80);
  String loc = doc["location"] | "Unknown";
  M5.Lcd.printf("Loc: %s", loc.c_str());

  M5.Lcd.setCursor(10, 110);
  int vibrationCount = doc["band_response"]["vibration_count"] | getDefaultVibrationCount(priority);

  if (vibrationCount < 0) {
    M5.Lcd.print("Vib: None");
  }
  else if (vibrationCount == 0) {
    M5.Lcd.print("Vib: Continue");
  }
  else {
    M5.Lcd.printf("Vib: %d times", vibrationCount);
  }
}


// ===============================
// 서버에서 vibration_count가 안 왔을 때 기본값
// -1 = 진동 없음
//  0 = 계속 진동
//  1~10 = 횟수 진동
// ===============================
int getDefaultVibrationCount(String priority) {
  if (priority == "HIGH") {
    return 0;
  }
  else if (priority == "MEDIUM") {
    return 3;
  }
  else {
    return 1;
  }
}


// ===============================
// 설정된 횟수만큼 진동
// ===============================
void triggerVibrationByCount(String priority, int count) {
  // -1이면 진동 없음
  if (count < 0) {
    digitalWrite(motorPin, LOW);
    vibrationDone = true;
    return;
  }

  // 0이면 계속 진동
  if (count == 0) {
    digitalWrite(motorPin, HIGH);
    return;
  }

  // 횟수 진동은 같은 알림에서 한 번만 실행
  if (vibrationDone) {
    return;
  }

  int onTime = 300;
  int offTime = 200;

  if (priority == "HIGH") {
    onTime = 500;
    offTime = 200;
  }
  else if (priority == "MEDIUM") {
    onTime = 400;
    offTime = 200;
  }
  else {
    onTime = 300;
    offTime = 200;
  }

  for (int i = 0; i < count; i++) {
    digitalWrite(motorPin, HIGH);
    delay(onTime);

    digitalWrite(motorPin, LOW);
    delay(offTime);
  }

  vibrationDone = true;
}


// ===============================
// 알림 확인 완료 처리
// ===============================
void clearScreenToPureBlack() {
  // 진동 즉시 차단
  digitalWrite(motorPin, LOW);

  WiFiClientSecure client;
  client.setInsecure();

  HTTPClient http;

  if (http.begin(client, String(baseUrl) + "/clear-alert")) {
    http.addHeader("ngrok-skip-browser-warning", "true");
    http.POST("");
    http.end();
  }

  M5.Lcd.fillScreen(WHITE);
  M5.Lcd.setTextColor(BLACK);
  M5.Lcd.setTextSize(2);
  M5.Lcd.setCursor(10, 40);
  M5.Lcd.println("CLEARING...");

  delay(1000);

  is_cleared = true;
  last_alert_state = false;
  vibrationDone = false;

  M5.Lcd.fillScreen(BLACK);
  drawHomeScreen();

  lastHomeUpdate = millis();
}