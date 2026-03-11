from .field import multiplier_mat_vecteur, additionner_f2
from .linear_code import LinearCode


def construire_H(m: int) -> list[list[int]]:
    """
    Construit la matrice de contrôle H de Ham(m).

    H ∈ M_{m, 2ᵐ-1}(F₂) est définie par la propriété fondamentale :
      la colonne j de H est la représentation binaire de j sur m bits,
      pour j = 1, ..., n = 2ᵐ - 1.

    Convention des lignes : la ligne r (0-indexed) correspond au bit de rang
    (m-1-r), soit le bit de poids fort (MSB) en premier :
      H[r][j-1] = (j >> (m-1-r)) & 1   pour j = 1..n

    Ainsi H[0] correspond au bit de poids fort (pₘ), H[m-1] au bit de poids
    faible (p₁). Cette convention correspond à celle de THEORIE.md section 8.2.

    Propriété clé : le syndrome s = H × e localise l'erreur — si une seule
    erreur e_j est présente, s = colonne j de H = représentation binaire de j
    en lecture MSB→LSB. La valeur binaire de s donne directement la position.

    Précondition : m ≥ 1.
    """
    assert m >= 1, f"m doit être ≥ 1, reçu {m}"
    n = 2 ** m - 1
    matrice_h = []

    for r in range(m):
        bit = m - 1 - r  # Rang du bit : MSB (m-1) en premier, LSB (0) en dernier
        ligne = [0] * n
        for j in range(1, n + 1):
            # (j >> bit) décale j de `bit` positions vers la droite → Amène le bit voulu en position 0
            # & 1 masque tous les autres bits → résultat ∈ {0, 1}
            ligne[j - 1] = (j >> bit) & 1
        matrice_h.append(ligne)

    return matrice_h


def construire_G(m: int) -> list[list[int]]:
    """
    Construit la matrice génératrice G de Ham(m).

    G ∈ M_{n,k}(F₂) avec n = 2ᵐ - 1, k = n - m.
    Le mot de code est ordonné selon les positions 1..n : les positions
    qui sont des puissances de 2 (1, 2, 4, ...) portent les bits de parité,
    les autres positions (3, 5, 6, 7, ...) portent les bits de données.

    Construction ligne par ligne (position p = i+1, 1-indexed) :
    - Si p est une position de données (d_idx-ième dans data_positions) :
        G[i] = vecteur unité e_{d_idx}
    - Si p est une position de parité 2^r :
        G[i][d_idx] = H[r][data_positions[d_idx] - 1]
      c'est-à-dire le r-ième bit de parité est le XOR des données d_idx
      dont la position data_positions[d_idx] a son bit r à 1 dans H.

    Précondition : m ≥ 2 (Ham(1) est trivial).
    """
    assert m >= 2, f"m doit être ≥ 2, reçu {m}"
    n = 2 ** m - 1
    k = n - m

    matrice_h = construire_H(m)

    # Identifier positions de données : non-puissances-de-2
    # Mais p est une puissance de 2 ⟺ p & (p-1) == 0
    # (une puissance de 2 a un seul bit à 1 ; p-1 retourne tous les bits en dessous → AND = 0)
    data_positions = []
    for j in range(1, n + 1):
        if (j & (j - 1)) != 0:  # j n'est pas une puissance de 2 → position de données
            data_positions.append(j)

    matrice_g = []
    for i in range(n):
        p = i + 1  # Position 1-indexed dans le codeword
        ligne = [0] * k
        if (p & (p - 1)) != 0:  # p n'est pas une puissance de 2 → position de données
            d_idx = data_positions.index(p)  # Rang de p parmi les positions de données
            ligne[d_idx] = 1  # Vecteur unité : ce bit de données se copie directement
        else:
            # p = 2^r_bit → position de parité, r_bit = rang du bit set (LSB-indexed)
            r_bit = 0
            temp = p
            while temp > 1:
                temp >>= 1  # Décale vers la droite jusqu'à ce qu'il ne reste que le 1
                r_bit += 1  # Compte le nombre de décalages = rang du bit set
            # H est MSB-first : le bit de rang r_bit (0=LSB) est à la ligne m-1-r_bit
            h_row = m - 1 - r_bit
            for d_idx in range(k):
                # Le bit de parité p vaut le XOR des données dont H[h_row][pos-1] = 1
                ligne[d_idx] = matrice_h[h_row][data_positions[d_idx] - 1]
        matrice_g.append(ligne)
    return matrice_g


def decoder(m: int, recu: list[int]) -> tuple[bool, int, list[int]]:
    """
    Décode un mot reçu r avec Ham(m) par la méthode du syndrome.

    Algorithme :
      1. Calculer le syndrome s = H × r
      2. Interpréter s comme un entier (H est MSB-first) :
            pos = Σ s[r] × 2^(m-1-r)   pour r = 0..m-1
            Équivalent à lire les bits de s de MSB → LSB.
      3. Si pos = 0 : aucune erreur détectée, r est un mot de code valide
      4. Si pos ≠ 0 : pos est la position de l'erreur (1-indexed) 
            Flipper le bit pos-1 (0-indexed) : r[pos-1] ⊕ 1

    Propriété fondamentale : pour une erreur unique en position j,
    s = H × e_j = colonne j de H = représentation binaire de j.
    Donc pos = valeur binaire de s = j. La correction est exacte.

    Retourne (error_detected, error_position, corrected) :
      - error_detected : True si le syndrome est non nul
      - error_position : position 1-based de l'erreur (0 si aucune)
      - corrected : mot corrigé (copie de recu si pas d'erreur)

    Précondition : len(r) == 2^m - 1.
    """
    n = 2 ** m - 1
    assert len(recu) == n, f"Mot reçu de longueur {len(recu)}, attendu n={n}"

    matrice_h = construire_H(m)
    syndrome = multiplier_mat_vecteur(matrice_h, recu)

    # H est MSB-first : la ligne r correspond au bit de poids 2^(m-1-r)
    # → lire syndrome comme un entier en ordre MSB→LSB
    pos = 0
    for r in range(m):
        pos += syndrome[r] * (2 ** (m - 1 - r))  # syndrome[0] = bit le plus fort

    if pos == 0:
        return False, 0, list(recu)

    corrected = list(recu)
    corrected[pos - 1] = additionner_f2(corrected[pos - 1], 1)  # Flip : ⊕ 1 (addition de 1 en F₂)
    return True, pos, corrected


def extraire_donnees(m: int, codeword: list[int]) -> list[int]:
    """
    Extrait les bits de données d'un mot de code Ham(m).

    Dans l'ordre Hamming (positions 1..n), les bits de données occupent
    les positions qui ne sont pas des puissances de 2 :
      data_positions = { j ∈ {1,..,n} : (j & (j-1)) ≠ 0 }

    Pour Ham(3) : positions 3, 5, 6, 7 → 4 bits de données (k=4).

    Précondition : len(codeword) == 2^m - 1.
    """
    n = 2 ** m - 1
    assert len(codeword) == n, (
        f"Mot de code de longueur {len(codeword)}, attendu n={n}"
    )
    
    # j & (j-1) != 0 : filtre les non-puissances-de-2 (positions de données)
    return [codeword[j - 1] for j in range(1, n + 1) if (j & (j - 1)) != 0]


def construire_code_hamming(m: int) -> LinearCode:
    """
    Construit et retourne le code de Hamming Ham(m) sous forme de LinearCode.

    Ham(m) a les paramètres :
      n = 2ᵐ - 1   (longueur du code)
      k = n - m    (dimension : nombre de bits de données)
      d = 3        (distance minimale → corrige 1 erreur, détecte 2 erreurs)

    Ham(m) est un code parfait : les boules de Hamming de rayon 1 centrées
    sur les 2ᵏ mots de code partitionnent exactement F₂ⁿ.

    G et H sont fournis explicitement car G n'est pas en forme systématique
    standard (I_k en premières lignes) — les positions parité/données sont
    entrelacées selon l'ordre Hamming.
    """
    return LinearCode(construire_G(m), construire_H(m))
