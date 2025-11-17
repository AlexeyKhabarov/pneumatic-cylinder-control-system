import numpy as np


class PistonController:
    def __init__(self, A=25.0, omega=0.95, Z=12, phi0=0):
        self.A = A
        self.omega = omega
        self.Z = Z
        self.phi0 = phi0

    def compute_piston_angle(self, i, t):
        t_start = (i - 1) * np.pi / (self.Z * self.omega)
        t_end = t_start + 2 * np.pi / self.omega

        if t < t_start or t > t_end:
            return 0.0
        else:
            phase = self.omega * (t - t_start)
            angle = self.A * np.sin(phase)
            return angle

    def compute_all_pistons(self, t, num_pistons=66):
        angles = []
        for i in range(1, num_pistons + 1):
            angles.append(self.compute_piston_angle(i, t))
        return angles

    def get_piston_active_time(self, i):
        t_start = (i - 1) * np.pi / (self.Z * self.omega)
        t_end = t_start + 2 * np.pi / self.omega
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
