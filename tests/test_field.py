import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from admiral_code.coding.field import (
    additionner_f2,
    multiplier_f2,
    additionner_vecteurs,
    poids_vecteur,
    distance_hamming,
    multiplier_mat_vecteur,
    multiplier_matrices,
    transposer,
)

# Matrice H de Ham(3)
H_HAM3 = [
    [0, 0, 0, 1, 1, 1, 1],
    [0, 1, 1, 0, 0, 1, 1],
    [1, 0, 1, 0, 1, 0, 1],
]

# Matrice G de Ham(3) (7×4)
G_HAM3 = [
    [1, 1, 0, 1],
    [1, 0, 1, 1],
    [1, 0, 0, 0],
    [0, 1, 1, 1],
    [0, 1, 0, 0],
    [0, 0, 1, 0],
    [0, 0, 0, 1],
]


def test_addition_f2():
    assert additionner_f2(0, 0) == 0
    assert additionner_f2(1, 0) == 1
    assert additionner_f2(0, 1) == 1
    assert additionner_f2(1, 1) == 0


def test_multiplication_f2():
    assert multiplier_f2(0, 0) == 0
    assert multiplier_f2(1, 0) == 0
    assert multiplier_f2(0, 1) == 0
    assert multiplier_f2(1, 1) == 1


def test_additionner_vecteurs():
    assert additionner_vecteurs([0, 0, 0], [0, 0, 0]) == [0, 0, 0]
    assert additionner_vecteurs([1, 0, 1], [0, 1, 1]) == [1, 1, 0]

    # Involution : v + v = 0
    v = [1, 0, 1, 1, 0]
    assert additionner_vecteurs(v, v) == [0, 0, 0, 0, 0]


def test_poids_vecteur():
    assert poids_vecteur([0, 0, 0, 0]) == 0
    assert poids_vecteur([1, 0, 1, 1]) == 3
    assert poids_vecteur([1, 1, 1, 1]) == 4


def test_distance_hamming():
    assert distance_hamming([0, 0, 0, 0], [0, 0, 0, 0]) == 0
    assert distance_hamming([1, 0, 1, 1], [1, 1, 1, 0]) == 2

    # Symétrie
    assert distance_hamming([1, 0, 1], [0, 1, 0]) == distance_hamming([0, 1, 0], [1, 0, 1])


def test_produit_mat_vecteur():
    assert multiplier_mat_vecteur(H_HAM3, [0, 0, 0, 0, 0, 0, 0]) == [0, 0, 0]
    # Colonne 4 de H = (1, 0, 0) → syndrome = position 4
    assert multiplier_mat_vecteur(H_HAM3, [0, 0, 0, 1, 0, 0, 0]) == [1, 0, 0]
    # Colonne 7 = (1, 1, 1)
    assert multiplier_mat_vecteur(H_HAM3, [0, 0, 0, 0, 0, 0, 1]) == [1, 1, 1]


def test_multiplier_matrices():
    # Propriété : H × G = 0 dans F₂
    hg = multiplier_matrices(H_HAM3, G_HAM3)
    assert hg == [[0] * 4 for _ in range(3)]


def test_transposer():
    mat = [[1, 2, 3], [4, 5, 6]]
    trans = transposer(mat)
    assert trans == [[1, 4], [2, 5], [3, 6]]

    # Double transposée = identité
    assert transposer(trans) == mat
