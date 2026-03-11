import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from admiral_code.coding.linear_code import LinearCode
from admiral_code.coding.field import poids_vecteur

# Ham(3) : n=7, k=4, d=3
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


def make_code() -> LinearCode:
    return LinearCode(G_HAM3, H_HAM3)


def test_parametres():
    code = make_code()
    assert code.n == 7
    assert code.k == 4


def test_encodage_noyau_de_H():
    # Tout mot de code c = G × m doit vérifier H × c = 0
    code = make_code()
    for mot in code.tous_les_mots_de_code():
        assert code.est_mot_de_code(mot), f"Mot {mot} n'est pas dans le code"


def test_syndrome_nul_sur_mot_de_code():
    code = make_code()
    codeword = code.encoder([1, 0, 1, 1])
    assert code.calculer_syndrome(codeword) == [0, 0, 0]


def test_syndrome_non_nul_sur_erreur():
    # Un mot de code corrompu d'1 bit doit avoir syndrome ≠ 0
    code = make_code()
    codeword = code.encoder([1, 0, 1, 1])
    for pos in range(7):
        corrupted = list(codeword)
        corrupted[pos] ^= 1
        syndrome = code.calculer_syndrome(corrupted)
        assert syndrome != [0, 0, 0], f"Syndrome nul pour erreur en position {pos}"


def test_distance_minimale():
    code = make_code()
    assert code.distance_minimale() == 3


def test_tous_les_mots_de_code_cardinalite():
    # 2^k = 2^4 = 16 mots de code
    code = make_code()
    mots = code.tous_les_mots_de_code()
    assert len(mots) == 16


def test_tous_les_mots_de_code_distincts():
    # Tous les mots doivent être distincts (injectivité de G)
    code = make_code()
    mots = code.tous_les_mots_de_code()
    tuples = [tuple(m) for m in mots]
    assert len(set(tuples)) == 16


def test_construire_controle_code_systematique():
    # Code systématique simple : G = [I_2 | P] avec P = [[1],[1]]
    # G (3×2) : I_2 = [[1,0],[0,1]], P = [[1,1]]
    G_sys = [
        [1, 0],  # ligne identité 1
        [0, 1],  # ligne identité 2
        [1, 1],  # ligne parité
    ]
    code = LinearCode(G_sys)  # H calculée automatiquement
    # H attendu = [P | I_1] = [[1, 1, 1]]
    assert code.H == [[1, 1, 1]]
    # Vérifier H × G = 0
    for mot in code.tous_les_mots_de_code():
        assert code.est_mot_de_code(mot)
