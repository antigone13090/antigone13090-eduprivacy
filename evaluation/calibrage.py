"""Simulation fictive. Exécuter depuis la racine : python -m evaluation.calibrage."""
import random
from fractions import Fraction
from statistics import mean

from backend.privacy import _clip, _laplace


def main():
    rng = random.Random(20261130)
    grades = [7 + i % 12 for i in range(30)]
    n = len(grades)
    total = sum(grades) * 100
    passed = sum(x >= 10 for x in grades)
    print("epsilon;erreur_moyenne_points_sur_20;erreur_taux_points_de_pourcentage")
    for eps in (Fraction(1, 4), Fraction(1, 2), Fraction(1), Fraction(2)):
        grade_errors, rate_errors = [], []
        for _ in range(256):
            noisy = _clip(_laplace(total, 2000, eps, rng.randrange), 0, 2000*n)
            grade_errors.append(abs(round(noisy/(100*n), 2) - total/(100*n)))
            noisy_pass = _clip(_laplace(passed, 1, eps, rng.randrange), 0, n)
            rate_errors.append(abs(round(noisy_pass*100/n, 2) - passed*100/n))
        print(f"{float(eps)};{mean(grade_errors):.3f};{mean(rate_errors):.3f}")


if __name__ == "__main__":
    main()
