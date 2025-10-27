import numpy as np


class PistonController:
    """Класс для управления поршнями по волновому алгоритму (только верхняя полуволна)"""

    def __init__(self, A=25.0, omega=0.95, Z=12, phi0=0):
        self.A = A
        self.omega = omega
        self.Z = Z
        self.phi0 = phi0

    def compute_piston_angle(self, i, t):
        """
        Вычисляет угол отклонения для i-го поршня в момент времени t
        Только верхняя полуволна синуса (0-A-0)
        """
        # Время начала работы поршня
        t_start = (i - 1) * np.pi / (self.Z * self.omega)
        # Время окончания работы поршня - пол периода
        t_end = t_start + np.pi / self.omega

        # Проверка активности поршня
        if t < t_start or t > t_end:
            return 0.0
        else:
            # Фаза от 0 до π в активном интервале
            phase = self.omega * (t - t_start)
            # Верхняя полуволна синуса: от 0 до A и обратно до 0
            angle = self.A * np.sin(phase)
            return angle

    def compute_all_pistons(self, t, num_pistons=66):
        angles = []
        for i in range(1, num_pistons + 1):
            angles.append(self.compute_piston_angle(i, t))
        return angles

    def get_piston_active_time(self, i):
        t_start = (i - 1) * np.pi / (self.Z * self.omega)
        t_end = t_start + np.pi / self.omega
        return t_start, t_end

    def set_wave_parameters(self, A=None, omega=None, Z=None, phi0=None):
        if A is not None:
            self.A = A
        if omega is not None:
            self.omega = omega
        if Z is not None:
            self.Z = Z
        if phi0 is not None:
            self.phi0 = phi0
