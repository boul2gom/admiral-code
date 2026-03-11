import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from admiral_code.coding.hamming import (
    construire_H,
    construire_G,
    decoder,
    extraire_donnees,
    construire_code_hamming,
)
from admiral_code.coding.field import multiplier_matrices

H_HAM3 = [
    [0, 0, 0, 1, 1, 1, 1],
    [0, 1, 1, 0, 0, 1, 1],
    [1, 0, 1, 0, 1, 0, 1],
]

G_HAM3 = [
    [1, 1, 0, 1],
    [1, 0, 1, 1],
    [1, 0, 0, 0],
    [0, 1, 1, 1],
    [0, 1, 0, 0],
    [0, 0, 1, 0],
    [0, 0, 0, 1],
]


def test_construire_H_ham3():
    assert construire_H(3) == H_HAM3


def test_construire_G_ham3():
    assert construire_G(3) == G_HAM3


def test_H_fois_G_nul():
    # Propriété fondamentale : H × G = 0 dans F₂
    hg = multiplier_matrices(construire_H(3), construire_G(3))
    assert hg == [[0] * 4 for _ in range(3)]


def test_decoder_pas_erreur():
    # Tout mot de code valide → pas d'erreur détectée
    code = construire_code_hamming(3)
    for mot in code.tous_mots_code():
        detected, pos, corrected = decoder(3, mot)
        assert not detected
        assert pos == 0
        assert corrected == mot


def test_decoder_erreur_unique():
    # Erreur à chaque position → détectée et corrigée
    code = construire_code_hamming(3)
    codeword = code.encoder([1, 0, 1, 1])
    for i in range(7):
        corrupted = list(codeword)
        corrupted[i] ^= 1
        detected, pos, corrected = decoder(3, corrupted)
        assert detected, f"Erreur en position {i+1} non détectée"
        assert pos == i + 1, f"Position détectée {pos}, attendu {i+1}"
        assert corrected == codeword, f"Correction incorrecte en position {i+1}"


def test_decoder_exemple_theorie():
    # Exemple de THEORIE.md section 9.3 : erreur en position 4
    recu = [1, 0, 1, 1, 1, 0, 1]
    detected, pos, corrected = decoder(3, recu)
    assert detected
    assert pos == 4
    assert corrected == [1, 0, 1, 0, 1, 0, 1]


def test_extraire_donnees():
    # Positions de données pour Ham(3) : 3, 5, 6, 7
    codeword = [1, 0, 1, 0, 1, 0, 1]  # exemple de THEORIE.md
    donnees = extraire_donnees(3, codeword)
    assert donnees == [1, 1, 0, 1]  # bits aux positions 3,5,6,7


def test_construire_code_hamming_parametres():
    code = construire_code_hamming(3)
    assert code.n == 7
    assert code.k == 4


def test_construire_code_hamming_distance():
    assert construire_code_hamming(3).distance_minimale() == 3
