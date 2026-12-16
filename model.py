from dataclasses import dataclass

LABELS = ["Сприйнятливі", "Латентні", "Інфіковані", "Одужали", "Померли", "Вакциновані"]


@dataclass
class Params:
    population: float = 1_000_000
    infected0: float = 100
    r0: float = 3.0               
    incubation: float = 5.0       
    duration: float = 7.0     
    mortality: float = 1.0      
    vaccination: float = 0.0     
    quarantine_day: float = 60
    quarantine_eff: float = 0.0   
    days: int = 300

    def validate(self):
        if not (self.population > 0 and 0 < self.infected0 <= self.population):
            raise ValueError("Потрібно: 0 < інфіковані на старті <= населення")
        if self.r0 < 0 or self.incubation < 1 or self.duration < 1:
            raise ValueError("R0 >= 0, інкубація та хвороба — не менше 1 дня")
        for value in (self.mortality, self.vaccination, self.quarantine_eff):
            if not 0 <= value <= 100:
                raise ValueError("Відсотки мають бути від 0 до 100")
        if not 1 <= self.days <= 3650:
            raise ValueError("Період: від 1 до 3650 днів")


def derivatives(y, beta, p):
    s, e, i, r, d, v = y
    alive = s + e + i + r + v
    infection = beta * s * i / alive if alive > 0 else 0.0
    onset = e / p.incubation
    removal = i / p.duration
    vacc = p.vaccination / 100 * s
    mu = p.mortality / 100
    return [-infection - vacc, infection - onset, onset - removal,
            (1 - mu) * removal, mu * removal, vacc]


def _add(y, k, a):
    return [yi + a * ki for yi, ki in zip(y, k)]


def euler_step(y, h, beta, p):
    return _add(y, derivatives(y, beta, p), h)


def rk4_step(y, h, beta, p):
    k1 = derivatives(y, beta, p)
    k2 = derivatives(_add(y, k1, h / 2), beta, p)
    k3 = derivatives(_add(y, k2, h / 2), beta, p)
    k4 = derivatives(_add(y, k3, h), beta, p)
    return [yi + h / 6 * (a + 2 * b + 2 * c + d)
            for yi, a, b, c, d in zip(y, k1, k2, k3, k4)]


METHODS = {"Рунге-Кутти 4": rk4_step, "Ейлера": euler_step}


def solve(p, method="Рунге-Кутти 4", h=0.5):
    """Повертає (список моментів часу, список станів)."""
    p.validate()
    if not 0 < h <= 1:
        raise ValueError("Крок h має бути в межах (0; 1]")
    step = METHODS[method]
    n = round(p.days / h)
    h = p.days / n
    y = [p.population - p.infected0, 0.0, p.infected0, 0.0, 0.0, 0.0]
    times, states = [0.0], [y]
    for k in range(n):
        t = k * h
        factor = 1 - p.quarantine_eff / 100 if t >= p.quarantine_day - 1e-9 else 1
        y = step(y, h, p.r0 / p.duration * factor, p)
        times.append((k + 1) * h)
        states.append(y)
    return times, states


def method_error(p, method, h):
    """Макс. відхилення I(t) від еталона (RK4, h=0.01), % від піку."""
    rt, ref = solve(p, "Рунге-Кутти 4", 0.01)
    times, states = solve(p, method, h)
    scale = (len(rt) - 1) / p.days
    peak = max(s[2] for s in ref)
    return 100 * max(abs(s[2] - ref[round(t * scale)][2])
                     for t, s in zip(times, states)) / peak


def summary(times, states):
    peak = max(range(len(states)), key=lambda k: states[k][2])
    end = states[-1]
    return {"Пік інфікованих": states[peak][2], "День піку": times[peak],
            "Всього заразилися": sum(end[1:5]), "Померли": end[4]}
