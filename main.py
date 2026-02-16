class TacticalDisplay(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.targets = []
        self.torpedoes = []
        self.time_elapsed = 0.0
        self.last_spawn = 0.0
        self.paused = False
        self.selected_target = None
        self.sonar_angle = 0.0
        self.focus = True
        self.fire_mode = False
        self.first_point = None
        self.second_point = None
        self.labels = []
        
        self.keyboard = Window.request_keyboard(self.keyboard_closed, self)
        if self.keyboard:
            self.keyboard.bind(on_key_down=self.on_key_down)
        else:
            print("Ошибка: не удалось захватить клавиатуру")
        
        Clock.schedule_interval(self.update, 1/60)
        
        # Пересчитываем при первом рендере
        self.bind(size=self.on_size)
        self.on_size()

    def on_size(self, *args):
        """Пересчёт масштаба и центра при изменении размера окна"""
        w, h = self.size
        MAX_DISTANCE_KBT = 250
        
        # Максимальный радиус — минимум из половины ширины и высоты
        max_radius_px = min(w // 2, h // 2)
        self.SCALE = max_radius_px / MAX_DISTANCE_KBT
        
        # Центр планшета — на 1/3 ширины (левая треть)
        self.CENTER_X = w // 3
        self.CENTER_Y = h // 2

    def to_screen(self, x_kbt, y_kbt):
        if math.isnan(x_kbt) or math.isnan(y_kbt):
            return (self.CENTER_X, self.CENTER_Y)
        return (
            self.CENTER_X + x_kbt * self.SCALE,
            self.CENTER_Y - y_kbt * self.SCALE
        )

    def draw_chart(self):
        with self.canvas:
            Color(0, 0, 0.12)
            Rectangle(pos=(0, 0), size=self.size)
            
            Color(0.2, 0.3, 0.5, 0.7)
            for dist in range(40, 251, 40):
                r = dist * self.SCALE
                Line(circle=(self.CENTER_X, self.CENTER_Y, r), width=1)
            for bearing in range(0, 360, 10):
                rad = math.radians(bearing - 90)
                end_x = self.CENTER_X + 250 * self.SCALE * math.cos(rad)
                end_y = self.CENTER_Y + 250 * self.SCALE * math.sin(rad)
                Line(points=[self.CENTER_X, self.CENTER_Y, end_x, end_y], width=1)

    def draw_labels(self):
        for label in self.labels:
            self.remove_widget(label)
        self.labels.clear()
        
        # Дистанции: только по 0°, 90°, 180°, 270°
        directions = {
            0: (0, -1),   # Север
            90: (1, 0),   # Восток
            180: (0, 1),  # Юг
            270: (-1, 0)  # Запад
        }
        
        for bearing, (dx, dy) in directions.items():
            for dist in range(40, 251, 40):
                r = dist * self.SCALE * 0.96
                x = self.CENTER_X + r * dx
                y = self.CENTER_Y + r * dy
                label = Label(
                    text=str(dist),
                    pos=(x - 12, y - 12),
                    size=(24, 24),
                    font_size=12,
                    color=(1, 1, 1, 1),
                    halign='center',
                    valign='middle'
                )
                self.add_widget(label)
                self.labels.append(label)
        
        # Пеленги: каждые 10°
        for bearing in range(0, 360, 10):
            rad = math.radians(bearing - 90)
            r = 250 * self.SCALE * 0.93
            x = self.CENTER_X + r * math.cos(rad)
            y = self.CENTER_Y + r * math.sin(rad)
            label = Label(
                text=str(bearing),
                pos=(x - 15, y - 15),
                size=(30, 30),
                font_size=11,
                color=(1, 1, 1, 1),
                halign='center',
                valign='middle'
            )
            self.add_widget(label)
            self.labels.append(label)

    def draw_sonar_beam(self):
        with self.canvas:
            rad = math.radians(self.sonar_angle - 90)
            end_x = self.CENTER_X + 250 * self.SCALE * math.cos(rad)
            end_y = self.CENTER_Y + 250 * self.SCALE * math.sin(rad)
            Color(0, 1, 0)
            Line(points=[self.CENTER_X, self.CENTER_Y, end_x, end_y], width=2)
            
            for offset in range(1, 16):
                trail_angle = (self.sonar_angle + offset) % 360
                trail_rad = math.radians(trail_angle - 90)
                tx = self.CENTER_X + 250 * self.SCALE * math.cos(trail_rad)
                ty = self.CENTER_Y + 250 * self.SCALE * math.sin(trail_rad)
                alpha = max(0, 1.0 - offset * 0.06)
                Color(0, alpha, 0)
                Line(points=[self.CENTER_X, self.CENTER_Y, tx, ty], width=1)

    def draw_targets(self):
        with self.canvas:
            for target in self.targets:
                if target is None:
                    continue
                    
                rad = math.radians(target.bearing - 90)
                x_kbt = target.distance * math.cos(rad)
                y_kbt = target.distance * math.sin(rad)
                x, y = self.to_screen(x_kbt, y_kbt)
                
                if target.is_classified:
                    if target.target_type == "SUBMARINE":
                        Color(0.6, 0.6, 0.6)
                        Ellipse(pos=(x - dp(7), y - dp(3.5)), size=(dp(14), dp(7)))
                    else:
                        color = (0, 0.4, 1) if target.target_type in ["DESTROYER", "FRIGATE"] else (0.55, 0.27, 0.07)
                        Color(*color)
                        width = dp(16)
                        length = dp(16) if target.target_type in ["DESTROYER", "FRIGATE"] else dp(32)
                        Line(rectangle=(x - width/2, y - length/2, width, length), width=2)
                    
                    Color(0, 0, 0)
                    Ellipse(pos=(x - dp(2), y - dp(2)), size=(dp(4), dp(4)))
                else:
                    if target.is_submerged:
                        if 70 <= target.distance <= 80:
                            Color(0, 1, 0)
                            size = dp(10)
                            points = [x, y - size, x - size/2, y + size/2, x + size/2, y + size/2]
                            Line(points=points + [x, y - size], width=2)
                    else:
                        if 245 <= target.distance <= 250:
                            Color(0, 1, 0)
                            size = dp(10)
                            points = [x, y - size, x - size/2, y + size/2, x + size/2, y + size/2]
                            Line(points=points + [x, y - size], width=2)
                
                if len(target.wake_points) > 1:
                    Color(0.5, 0.5, 0.8, 0.6)
                    points = []
                    for wx, wy in target.wake_points:
                        sx, sy = self.to_screen(wx, wy)
                        points.extend([sx, sy])
                    Line(points=points, width=1.5)

    def draw_torpedoes(self):
        with self.canvas:
            for torpedo in self.torpedoes:
                if torpedo is None:
                    continue
                x, y = self.to_screen(torpedo.x, torpedo.y)
                if torpedo.phase == 0:
                    Color(0.4, 0.4, 1)
                else:
                    Color(1, 0.4, 1)
                Ellipse(pos=(x - dp(3), y - dp(3)), size=(dp(6), dp(6)))
                
                trail_length = 10
                if torpedo.manual_trajectory:
                    if torpedo.phase == 0 and torpedo.approach_point:
                        ax, ay = torpedo.approach_point
                        tx, ty = self.to_screen(ax, ay)
                        Line(points=[tx, ty, x, y], width=2)
                    elif torpedo.phase >= 1 and torpedo.entry_point:
                        ex, ey = torpedo.entry_point
                        tx, ty = self.to_screen(ex, ey)
                        Line(points=[tx, ty, x, y], width=2)
                else:
                    trail_bearing = torpedo.kiel_bearing
                    trail_rad = math.radians(trail_bearing - 90)
                    trail_x = x - trail_length * math.cos(trail_rad)
                    trail_y = y - trail_length * math.sin(trail_rad)
                    Line(points=[trail_x, trail_y, x, y], width=2)

    def update(self, dt):
        if self.paused:
            return
            
        self.time_elapsed += dt
        self.sonar_angle = (self.sonar_angle - 30 * dt) % 360
        
        if self.time_elapsed - self.last_spawn > SPAWN_INTERVAL and len(self.targets) < 6:
            new_target = self.generate_target()
            if new_target is not None:
                self.targets.append(new_target)
            self.last_spawn = self.time_elapsed

        for target in self.targets[:]:
            if target is None:
                self.targets.remove(target)
                continue
            try:
                target.update(dt)
                if target.distance > 250 * 1.3:
                    self.targets.remove(target)
                elif target.is_submerged:
                    target.is_classified = target.distance < 70
                else:
                    target.is_classified = target.distance < 245
            except Exception as e:
                print(f"Ошибка обновления цели: {e}")
                self.targets.remove(target)

        for torpedo in self.torpedoes[:]:
            if torpedo is None:
                self.torpedoes.remove(torpedo)
                continue
            try:
                torpedo.update(dt, self.targets)
                
                for target in self.targets[:]:
                    if not torpedo.manual_trajectory and torpedo.target_id == target.id:
                        tx, ty = target.get_position()
                        distance = math.hypot(torpedo.x - tx, torpedo.y - ty)
                        if distance < 0.5:
                            print(f"ПОПАДАНИЕ в {target.target_type} Ц{target.id}!")
                            self.targets.remove(target)
                            self.torpedoes.remove(torpedo)
                            break
                    elif torpedo.manual_trajectory and torpedo.phase == 2:
                        tx, ty = target.get_position()
                        distance = math.hypot(torpedo.x - tx, torpedo.y - ty)
                        if distance < 0.5:
                            print(f"ПОПАДАНИЕ в {target.target_type} Ц{target.id}!")
                            self.targets.remove(target)
                            self.torpedoes.remove(torpedo)
                            break
                
                if math.hypot(torpedo.x, torpedo.y) > 300.0:
                    self.torpedoes.remove(torpedo)
            except Exception as e:
                print(f"Ошибка обновления торпеды: {e}")
                self.torpedoes.remove(torpedo)

        self.canvas.clear()
        self.draw_chart()
        self.draw_sonar_beam()
        self.draw_targets()
        self.draw_torpedoes()
        self.draw_labels()

    # ... остальные методы (on_touch_down, launch_torpedo_pl и т.д.) — без изменений

    def on_touch_down(self, touch):
        if self.paused:
            return False
            
        if self.fire_mode:
            x_kbt = (touch.x - CENTER_X) / SCALE
            y_kbt = (CENTER_Y - touch.y) / SCALE
            
            if self.first_point is None:
                self.first_point = (x_kbt, y_kbt)
                print("Выбрана точка поворота")
            else:
                self.second_point = (x_kbt, y_kbt)
                self.launch_torpedo_manual()
                self.fire_mode = False
                self.first_point = None
                self.second_point = None
        else:
            min_dist = 40
            closest = None
            
            for target in self.targets:
                if target is None:
                    continue
                rad = math.radians(target.bearing - 90)
                x_kbt = target.distance * math.cos(rad)
                y_kbt = target.distance * math.sin(rad)
                x, y = self.to_screen(x_kbt, y_kbt)
                
                d = math.hypot(touch.x - x, touch.y - y)
                if d < min_dist:
                    min_dist, closest = d, target
                    
            self.selected_target = closest
            if closest:
                print(f"Выбрана цель: {closest.target_type} Ц{closest.id}, is_submerged={closest.is_submerged}")
        return True

    def launch_torpedo_pl(self):
        if not self.selected_target or not self.selected_target.is_submerged:
            return
        torpedo = Torpedo(bearing=0, target_id=self.selected_target.id, target_type=self.selected_target.target_type)
        torpedo.calculate_trajectory(self.selected_target)
        self.torpedoes.append(torpedo)
        print(f"Пущена торпеда по ПЛ Ц{self.selected_target.id}")

    def launch_torpedo_manual(self):
        if self.first_point is None or self.second_point is None:
            return
            
        torpedo = Torpedo(bearing=0)
        torpedo.manual_trajectory = True
        torpedo.phase = 0
        torpedo.approach_point = self.first_point
        torpedo.entry_point = self.second_point
        
        dx = self.first_point[0]
        dy = self.first_point[1]
        bearing = (math.degrees(math.atan2(dx, -dy)) + 360) % 360
        torpedo.bearing = bearing
        
        self.torpedoes.append(torpedo)
        print("Торпеда запущена по двум точкам")

    def reset_simulation(self):
        self.targets = [t for t in self.targets if t is not None]
        self.torpedoes = [t for t in self.torpedoes if t is not None]
        self.time_elapsed = 0.0
        self.last_spawn = 0.0
        self.selected_target = None
        self.fire_mode = False
        self.first_point = None
        self.second_point = None
        for label in self.labels:
            self.remove_widget(label)
        self.labels.clear()

class TorpedoSimulatorApp(App):
    def build(self):
        return TacticalDisplay()

if __name__ == '__main__':
    TorpedoSimulatorApp().run()