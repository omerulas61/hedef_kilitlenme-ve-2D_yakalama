import time
from datetime import datetime

import cv2
import numpy as np

# ---------------- AYARLAR ----------------
KAYNAK = 0       


ALT_RENK = np.array([10, 160, 80])
UST_RENK = np.array([25, 255, 255])

MIN_ORAN = 0.06            # yuzde 6 yer kaplama 
KIRMIZI = (0, 0, 255)      # BGR
SARI = (0, 255, 255)
YAZI = cv2.FONT_HERSHEY_SIMPLEX
# -----------------------------------------

kamera = cv2.VideoCapture(KAYNAK)
kilit_baslangic = None     # Kilidin başladığı an

while True:
    ok, kare = kamera.read()
    if not ok:
        break

    H, W = kare.shape[:2]

    # 1) Hedef Vuruş Alanı: yatayda %25, dikeyde %10 boşluk
    av_x1, av_x2 = int(W * 0.25), int(W * 0.75)
    av_y1, av_y2 = int(H * 0.10), int(H * 0.90)
    cv2.rectangle(kare, (av_x1, av_y1), (av_x2, av_y2), SARI, 2)

    # 2) Renk tespiti: HSV + maske + kontur
    hsv = cv2.cvtColor(kare, cv2.COLOR_BGR2HSV)
    maske = cv2.inRange(hsv, ALT_RENK, UST_RENK)            
    maske = cv2.erode(maske, None, iterations=2)    # küçük gürültüleri sil
    maske = cv2.dilate(maske, None, iterations=2)
    konturlar, _ = cv2.findContours(maske, cv2.RETR_EXTERNAL,
                                    cv2.CHAIN_APPROX_SIMPLE)

    kilit = False
    if konturlar:
        nesne = max(konturlar, key=cv2.contourArea)  # en büyük nesne
        x, y, w, h = cv2.boundingRect(nesne)

        # 3) Kilitlenme dörtgeni: kırmızı, 2 piksel kalınlık
        cv2.rectangle(kare, (x, y), (x + w, y + h), KIRMIZI, 2)

        # 4) Kilit koşulu
        mx, my = x + w // 2, y + h // 2
        merkez_icinde = av_x1 <= mx <= av_x2 and av_y1 <= my <= av_y2
        yeterli_buyuk = w >= W * MIN_ORAN or h >= H * MIN_ORAN
        kilit = merkez_icinde and yeterli_buyuk

    # 5) Kilit yazısı ve sayaç
    if kilit:
        if kilit_baslangic is None:
            kilit_baslangic = time.time()
        sure = time.time() - kilit_baslangic
        cv2.putText(kare, "kilit var", (20, 40), YAZI, 1, KIRMIZI, 2)
        cv2.putText(kare, f"Sure: {sure:.2f} s", (20, 80), YAZI, 0.8, KIRMIZI, 2)
    else:
        kilit_baslangic = None   # kilit koptu, sayaç sıfırlanır

    # 6) Sağ üst köşeye milisaniyeli saat
    saat = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    (yazi_gen, _), _ = cv2.getTextSize(saat, YAZI, 0.7, 2)
    cv2.putText(kare, saat, (W - yazi_gen - 10, 30), YAZI, 0.7, (255, 255, 255), 2)

    cv2.imshow("Hedef Kilitlenme", kare)
    cv2.imshow("Maske", maske)   

    cv2.waitKey(1)

