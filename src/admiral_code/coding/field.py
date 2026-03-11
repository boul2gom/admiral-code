def additionner_f2(bit_a: int, bit_b: int) -> int:
    """
    Addition dans le corps fini F₂ = {0, 1}.

    Dans F₂, l'addition est définie par la table :
      0 + 0 = 0,  0 + 1 = 1,  1 + 0 = 1,  1 + 1 = 0

    Propriété clé : 1 + 1 = 0 (et non 2) — chaque élément est son propre opposé.
    Correspond au XOR bit à bit (^) : résultat = a ^ b.
    """
    return bit_a ^ bit_b  # XOR : vaut 1 ⟺ les deux bits diffèrent


def multiplier_f2(bit_a: int, bit_b: int) -> int:
    """
    Multiplication dans le corps fini F₂ = {0, 1}.

    Dans F₂, la multiplication est définie par la table :
      0 × 0 = 0,  0 × 1 = 0,  1 × 0 = 0,  1 × 1 = 1

    Propriété clé : le produit vaut 1 seulement si les deux opérandes valent 1.
    Correspond au ET logique donc au AND bit à bit (&) : résultat = a & b.
    """
    return bit_a & bit_b  # AND : vaut 1 ⟺ les deux bits valent 1


def additionner_vecteurs(vecteur_a: list[int], vecteur_b: list[int]) -> list[int]:
    """
    Addition composante par composante de deux vecteurs de F₂ⁿ.

    Pour u, v ∈ F₂ⁿ, le résultat w ∈ F₂ⁿ est défini par :
      w[i] = u[i] ⊕ v[i]   pour tout i ∈ {0, ..., n-1}

    Propriétés :
    - Commutativité : u + v = v + u
    - Involution : u + u = 0  (le vecteur nul)
    - Élément neutre : u + 0 = u

    Précondition : len(u) == len(v).
    """
    assert len(vecteur_a) == len(vecteur_b), (
        f"Vecteurs de longueurs différentes : {len(vecteur_a)} != {len(vecteur_b)}"
    )

    n = len(vecteur_a)
    result = [0] * n

    for i in range(n):
        result[i] = additionner_f2(vecteur_a[i], vecteur_b[i])  # ⊕ composante par composante

    return result


def poids_vecteur(vecteur: list[int]) -> int:
    """
    Poids de Hamming d'un vecteur binaire.

    Le poids de Hamming w(v) est le nombre de coordonnées non nulles :
      w(v) = |{ i : v[i] = 1 }|

    Pour les codes correcteurs d'erreurs, w(e) représente le nombre
    d'erreurs (mensonges) introduites par le canal (l'adversaire).
    """
    count = 0

    for bit in vecteur:
        count += bit  # bit ∈ {0,1} donc += compte les 1

    return count


def distance_hamming(vecteur_a: list[int], vecteur_b: list[int]) -> int:
    """
    Distance de Hamming entre deux vecteurs binaires de même longueur.

    La distance de Hamming est définie par :
      d_H(u, v) = w(u ⊕ v) = |{ i : u[i] ≠ v[i] }|

    C'est le nombre de positions où les deux vecteurs diffèrent.
    Elle vérifie les axiomes d'une distance (positivité, symétrie,
    inégalité triangulaire), ce qui fait de F₂ⁿ un espace métrique.

    Application Bataille Navale :
      d_H(réponses_reçues, vraies_réponses) = nombre de mensonges.

    Précondition : len(u) == len(v).
    """
    assert len(vecteur_a) == len(vecteur_b), (
        f"Vecteurs de longueurs différentes : {len(vecteur_a)} != {len(vecteur_b)}"
    )

    return poids_vecteur(additionner_vecteurs(vecteur_a, vecteur_b))  # w(u ⊕ v)


def multiplier_mat_vecteur(matrice: list[list[int]], vecteur: list[int]) -> list[int]:
    """
    Produit matrice-vecteur dans F₂.

    Pour M ∈ M_{p,n}(F₂) et v ∈ F₂ⁿ, le résultat w ∈ F₂ᵖ est :
      w[i] = Σⱼ M[i][j] × v[j]   (mod 2)

    Chaque composante est un produit scalaire dans F₂ :
    on somme les produits terme à terme, puis on réduit modulo 2.

    Utilisé pour calculer le syndrome s = H × r et vérifier
    si un mot reçu appartient au code C = Im(G) ⊆ F₂ⁿ (s = 0 ⟺ r ∈ C).

    Précondition : len(v) == len(M[0]).
    """
    assert len(vecteur) == len(matrice[0]), (
        f"Dimensions incompatibles : vecteur {len(vecteur)}, matrice colonnes {len(matrice[0])}"
    )

    p = len(matrice)
    n = len(vecteur)
    result = [0] * p

    for i in range(p):
        dot = 0  # Produit scalaire de la ligne i avec vecteur, dans F₂
        for j in range(n):
            # dot += M[i][j] × v[j] mod 2
            dot = additionner_f2(dot, multiplier_f2(matrice[i][j], vecteur[j]))
        result[i] = dot

    return result


def multiplier_matrices(matrice_a: list[list[int]], matrice_b: list[list[int]]) -> list[list[int]]:
    """
    Produit matrice-matrice dans F₂.

    Pour A ∈ M_{p,n}(F₂) et B ∈ M_{n,q}(F₂), le résultat C ∈ M_{p,q}(F₂) est :
      C[i][j] = Σₖ A[i][k] × B[k][j]   (mod 2)

    Propriété fondamentale : H × G = 0 dans F₂,
    où H est la matrice de contrôle et G la matrice génératrice
    d'un même code linéaire. C'est la définition même de H.

    Précondition : len(A[0]) == len(B)  (dimensions compatibles).
    """
    assert len(matrice_a[0]) == len(matrice_b), (
        f"Dimensions incompatibles : matrice_a colonnes {len(matrice_a[0])}, matrice_b lignes {len(matrice_b)}"
    )

    p = len(matrice_a)
    n = len(matrice_b)
    q = len(matrice_b[0])
    result = [[0] * q for _ in range(p)]

    for i in range(p):
        for j in range(q):
            dot = 0  # Produit scalaire ligne i de A avec colonne j de B, dans F₂
            for k in range(n):
                product = multiplier_f2(matrice_a[i][k], matrice_b[k][j])
                dot = additionner_f2(dot, product)  # Addition mod 2
            result[i][j] = dot

    return result


def transposer(matrice: list[list[int]]) -> list[list[int]]:
    """
    Transposée d'une matrice binaire.

    Pour M ∈ M_{p,n}(F₂), la transposée Mᵀ ∈ M_{n,p}(F₂) est définie par :
      Mᵀ[j][i] = M[i][j]   pour tout i ∈ {0,..,p-1}, j ∈ {0,..,n-1}

    Utilisée notamment pour passer de la forme G = [Iₖ | Pᵀ]ᵀ
    à la construction de H = [P | I_{n-k}] pour les codes systématiques.
    """
    p = len(matrice)
    n = len(matrice[0])
    result = [[0] * p for _ in range(n)]  # Résultat n×p (lignes/colonnes échangées)

    for i in range(p):
        for j in range(n):
            result[j][i] = matrice[i][j]  # M[i][j] devient Mᵀ[j][i]

    return result
