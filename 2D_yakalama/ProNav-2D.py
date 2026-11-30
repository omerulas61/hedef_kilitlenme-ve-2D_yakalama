import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.widgets import Slider, Button
from matplotlib.patches import Polygon

# ---------------- 1. BAŞLANGIÇ PARAMETRELERİ ----------------
dt = 0.1
N = 4.0
vp = 25.0  # Dron Hızı (Sabit)

SINIR_MIN, SINIR_MAX = -500.0, 2500.0  # YENİ: ihlal sınırı (x ve y için)

target_state = {
    'vt': 20.0,
    'heading_t': np.radians(0),
    'turn_speed': np.radians(30),
    'accel': 5.0,
    'left': False, 'right': False, 'up': False, 'down': False,
    'paused': False,
    'reset': False
}

x_drone_hist, y_drone_hist = [], []
x_target_hist, y_target_hist = [], []

fig, ax = plt.subplots(figsize=(10, 8))   #25 - 31 e kadar açılan pencere arayüzü
plt.subplots_adjust(bottom=0.25, right=0.75)
ax.set_xlim(-1000, 3000)
ax.set_ylim(-1000, 3000)
ax.set_aspect('equal')
drone_line, = ax.plot([], [], color='red', linewidth=2, label='Kamikaze (ProNav)')   #bunlar tanımlama tablosu arayüzü
target_line, = ax.plot([], [], color='blue', linestyle='--', linewidth=2, label='Sen (Hedef)')


base_triangle = np.array([  #burası cisim ikonları
    [60.0, 0.0],
    [-30.0, 30.0],
    [-30.0, -30.0]
])

drone_patch = Polygon(base_triangle, facecolor='red', edgecolor='black', label='Kamikaze Dron')
target_patch = Polygon(base_triangle, facecolor='blue', edgecolor='black', label='Sen (Hedef)')

ax.add_patch(drone_patch)
ax.add_patch(target_patch)

explosion, = ax.plot([], [], 'kX', markersize=15, label='Çarpışma / İmha')
speed_text = ax.text(0, 0, '', color='blue', fontweight='bold', fontsize=10)

# YENİ: Sınır ihlali yazısı (grafiğin üst ortasında)
violation_text = ax.text(0.5, 0.92, '', transform=ax.transAxes,
                         ha='center', va='center', color='red',
                         fontsize=24, fontweight='bold')


def sinir_disinda(x, y):  # YENİ: x veya y sınırın dışındaysa True
    return not (SINIR_MIN <= x <= SINIR_MAX and SINIR_MIN <= y <= SINIR_MAX)


def get_rotated_triangle(x, y, heading):
    rot_matrix = np.array([
        [np.cos(heading), -np.sin(heading)],
        [np.sin(heading), np.cos(heading)]
    ])
    rotated = base_triangle @ rot_matrix.T
    return rotated + np.array([x, y])


# ---------------- 2. KLAVYE KONTROLLERİ ----------------
def on_press(event):
    if event.key == 'left':
        target_state['left'] = True
    elif event.key == 'right':
        target_state['right'] = True
    elif event.key == 'up':
        target_state['up'] = True
    elif event.key == 'down':
        target_state['down'] = True
    elif event.key == ' ':
        target_state['paused'] = not target_state['paused']


def on_release(event):
    if event.key == 'left':
        target_state['left'] = False
    elif event.key == 'right':
        target_state['right'] = False
    elif event.key == 'up':
        target_state['up'] = False
    elif event.key == 'down':
        target_state['down'] = False


fig.canvas.mpl_connect('key_press_event', on_press)         #burası bizim klyeden veya fareye bastık mı çektik mi onu detect ediyo
fig.canvas.mpl_connect('key_release_event', on_release)

# ---------------- 3. ARAYÜZ (SLIDER VE BUTON) ----------------

ax_slider = plt.axes([0.15, 0.1, 0.55, 0.03], facecolor='lightgoldenrodyellow')
speed_slider = Slider(ax=ax_slider, label='Oyun Hızı (x)', valmin=1, valmax=10, valinit=1, valstep=0.5)


ax_button = plt.axes([0.78, 0.09, 0.15, 0.05])
btn_restart = Button(ax_button, 'Yeniden Başlat', color='lightgreen', hovercolor='palegreen')



def reset_game(event):              # YENİ: Butona Tıklanınca Çalışacak Sıfırlama Fonksiyonu
    target_state['reset'] = True

    x_drone_hist.clear()
    y_drone_hist.clear()
    x_target_hist.clear()
    y_target_hist.clear()


    target_state['vt'] = 20.0
    target_state['heading_t'] = np.radians(0)
    target_state['left'] = False
    target_state['right'] = False
    target_state['up'] = False
    target_state['down'] = False
    target_state['paused'] = False

    # Animasyon patlama durumunda durduysa tekrar ayağa kaldır
    ani.event_source.start()


btn_restart.on_clicked(reset_game)


# ---------------- 4. MATEMATİK VE FİZİK DÖNGÜSÜ ----------------
def data_gen():

    xt, yt, xp, yp, heading_p, t, hit = 1000.0, 1000.0, 0.0, 0.0, np.radians(45), 0.0, False

    while True:
        # Eğer butona basıldıysa her şeyi başlangıç noktasına ışınla
        if target_state['reset']:
            xt, yt, xp, yp, heading_p, t, hit = 1000.0, 1000.0, 0.0, 0.0, np.radians(45), 0.0, False
            target_state['reset'] = False

        if target_state['paused']:
            yield xp, yp, heading_p, xt, yt, target_state['heading_t'], target_state['vt'], hit, True
            continue

        if hit:
            yield xp, yp, heading_p, xt, yt, target_state['heading_t'], target_state['vt'], hit, False
            continue

        current_speed = int(speed_slider.val)
        for _ in range(current_speed):
            if target_state['left']:  target_state['heading_t'] += target_state['turn_speed'] * dt
            if target_state['right']: target_state['heading_t'] -= target_state['turn_speed'] * dt
            if target_state['up']:    target_state['vt'] += target_state['accel'] * dt
            if target_state['down']:
                target_state['vt'] -= target_state['accel'] * dt
                target_state['vt'] = max(2.0, target_state['vt'])

            vt = target_state['vt']
            heading_t = target_state['heading_t']

            rx = xt - xp
            ry = yt - yp
            R = np.hypot(rx, ry) #bu bizim LOS

            if R < 5.0:
                hit = True
                break

            vtx, vty = vt * np.cos(heading_t), vt * np.sin(heading_t)
            vpx, vpy = vp * np.cos(heading_p), vp * np.sin(heading_p)
            vrx = vtx - vpx
            vry = vty - vpy

            LOS_rate = (rx * vry - ry * vrx) / (R ** 2)
            turn_rate = N * LOS_rate
            heading_p += turn_rate * dt

            xp += vp * np.cos(heading_p) * dt
            yp += vp * np.sin(heading_p) * dt
            xt += vtx * dt
            yt += vty * dt
            t += dt

            X_MIN, X_MAX = -1000.0, 3000.0
            Y_MIN, Y_MAX = -1000.0, 3000.0   #koordinatları sınırlar içerisinde tutmak için
            xp = np.clip(xp, X_MIN, X_MAX)
            yp = np.clip(yp, Y_MIN, Y_MAX)
            xt = np.clip(xt, X_MIN, X_MAX)
            yt = np.clip(yt, Y_MIN, Y_MAX)

        yield xp, yp, heading_p, xt, yt, target_state['heading_t'], target_state['vt'], hit, False


# ---------------- 5. ÇİZİM GÜNCELLEME ----------------
def update(data):
    xp, yp, heading_p, xt, yt, heading_t, vt_current, hit, is_paused = data

    if hit:
        explosion.set_data([xp], [yp])
        drone_patch.set_visible(False)
        target_patch.set_visible(False)
        speed_text.set_text('')
        violation_text.set_text('')  # YENİ
        ani.event_source.stop()

    else:
        # YENİ: Yeniden başlama durumunda görünürlüğü ve patlamayı temizle
        drone_patch.set_visible(True)
        target_patch.set_visible(True)
        explosion.set_data([], [])

        # YENİ: Sınır ihlali kontrolü
        if sinir_disinda(xt, yt):
            violation_text.set_text('SINIR İHLALİ!')
        else:
            violation_text.set_text('')

        x_drone_hist.append(xp)
        y_drone_hist.append(yp)
        x_target_hist.append(xt)
        y_target_hist.append(yt)

        drone_patch.set_xy(get_rotated_triangle(xp, yp, heading_p))
        target_patch.set_xy(get_rotated_triangle(xt, yt, heading_t))

        speed_text.set_position((xt + 80, yt - 50))
        speed_text.set_text(f"{vt_current:.1f} m/s")

    drone_line.set_data(x_drone_hist, y_drone_hist)
    target_line.set_data(x_target_hist, y_target_hist)

    return drone_line, target_line, drone_patch, target_patch, explosion, speed_text, violation_text  # YENİ: violation_text


ani = animation.FuncAnimation(fig, update, frames=data_gen, interval=15, blit=True, repeat=False, save_count=2000)

ax.legend(bbox_to_anchor=(1.02, 1), loc='upper left', borderaxespad=0.)
ax.grid(True)
plt.show()