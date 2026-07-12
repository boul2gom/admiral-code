from .field import multiplier_mat_vecteur, poids_vecteur


class LinearCode:
    """
    Code linéaire (k, n, d) défini par sa matrice génératrice G ∈ M_{n,k}(F₂).

    Un code linéaire est l'image d'une application linéaire injective :
      φ : F₂ᵏ → F₂ⁿ,   m ↦ G × m

    L'ensemble des mots de code C = Im(G) est un sous-espace vectoriel de F₂ⁿ
    de dimension k, contenant exactement 2ᵏ éléments.

    Application : k = nombre de tirs utiles (données),
    n = k + (n-k) avec n-k tirs de contrôle pour détecter les mensonges.
    """

    def __init__(
        self,
        matrice_g: list[list[int]],
        matrice_h: list[list[int]] | None = None,
    ):
        """
        Initialise le code avec la matrice génératrice G ∈ M_{n,k}(F₂).

        Si matrice_h est fournie, elle est utilisée directement comme matrice de contrôle.
        Sinon, H est calculée à la demande via construire_controle (code systématique).

        Précondition : matrice_g non vide et toutes les lignes de même longueur.
        """
        assert matrice_g and matrice_g[0], "La matrice G ne peut pas être vide"

        self._G = matrice_g
        self._n = len(matrice_g)  # n = nombre de lignes = longueur du codeword
        self._k = len(matrice_g[0])  # k = nombre de colonnes = longueur du message
        self._H = matrice_h  # None si H doit être calculée à la demande
        self._d = None  # None jusqu'au premier appel de distance_minimale

    @property
    def n(self) -> int:
        return self._n

    @property
    def k(self) -> int:
        return self._k

    @property
    def G(self) -> list[list[int]]:
        return self._G

    @property
    def H(self) -> list[list[int]]:
        """
        Matrice de contrôle H ∈ M_{n-k, n}(F₂), calculée une seule fois.

        H vérifie la propriété fondamentale :
          H × c = 0   ⟺   c ∈ C = Im(G)

        Si H n'a pas été fournie à la construction, elle est calculée par
        construire_controle (requiert G en forme systématique).
        """
        if self._H is None:  # H n'est construite qu'au premier accès
            self._H = self.construire_controle()

        return self._H

    def encoder(self, message: list[int]) -> list[int]:
        """
        Encode un message m ∈ F₂ᵏ en un mot de code c ∈ F₂ⁿ.

        Calcule c = G × m dans F₂ :
          c[i] = Σⱼ G[i][j] × m[j]   (mod 2)

        Précondition : len(m) == k.
        """
        assert len(message) == self._k, (
            f"Message de longueur {len(message)}, attendu k={self._k}"
        )

        return multiplier_mat_vecteur(self._G, message)  # c = G × m

    def est_mot_code(self, mot: list[int]) -> bool:
        """
        Vérifie si un vecteur mot ∈ F₂ⁿ est un mot de code.

        Un vecteur appartient au code C si et seulement si son syndrome est nul :
          mot ∈ C   ⟺   H × mot = 0

        Précondition : len(mot) == n.
        """
        assert len(mot) == self._n, f"Mot de longueur {len(mot)}, attendu n={self._n}"

        syndrome = multiplier_mat_vecteur(self.H, mot)  # s = H × mot
        for bit in syndrome:
            if bit != 0:  # Syndrome non nul → mot n'est pas un codeword
                return False
        return True

    def calculer_syndrome(self, recu: list[int]) -> list[int]:
        """
        Calcule le syndrome s = H × r d'un mot reçu r ∈ F₂ⁿ.

        Propriété fondamentale : s = H × r = H × (c + e) = H × e.
        Le syndrome ne dépend que du vecteur d'erreurs e, pas du message c.
        Si s = 0, aucune erreur détectée. Si s ≠ 0, erreur détectée.

        Application Bataille Navale : r = réponses reçues (potentiellement mensongères),
        s révèle la position du mensonge sans connaître le message original.

        Précondition : len(r) == n.
        """
        assert len(recu) == self._n, (
            f"Mot reçu de longueur {len(recu)}, attendu n={self._n}"
        )

        return multiplier_mat_vecteur(self.H, recu)  # s = H × r

    def tous_mots_code(self) -> list[list[int]]:
        """
        Génère les 2ᵏ mots de code de C = Im(G).

        Pour chaque message m ∈ F₂ᵏ (encodé comme entier i ∈ {0,..,2ᵏ-1}),
        calcule le mot de code correspondant c = G × m.

        Complexité : O(2ᵏ × n × k). Exponentiel en k — à utiliser uniquement
        pour k ≤ 20 environ (k=4 pour Ham(3) → 16 mots de code).
        """
        mots = []

        for i in range(2**self._k):  # i parcourt tous les messages possibles (0..2^k-1)
            message = [0] * self._k
            for j in range(self._k):
                # (i >> j) décale i de j positions vers la droite → amène le j-ième bit en position 0
                # & 1 masque tous les autres bits → résultat ∈ {0, 1}
                message[j] = (i >> j) & 1
            mots.append(self.encoder(message))

        return mots

    def distance_minimale(self) -> int:
        """
        Calcule la distance minimale d du code.

        Pour un code linéaire, la distance minimale est égale au poids
        minimum non nul parmi tous les mots de code :
          d = min{ w(c) : c ∈ C, c ≠ 0 }

        Propriété : d détermine les capacités de correction (⌊(d-1)/2⌋ erreurs)
        et de détection (d-1 erreurs) du code.

        Résultat mis en cache après le premier calcul.
        """
        if self._d is None:
            min_poids = (
                self._n + 1
            )  # Borne supérieure initiale : aucun mot ne peut avoir un poids > n

            for mot in self.tous_mots_code():
                poids = poids_vecteur(mot)
                if poids > 0 and poids < min_poids:  # Ignore le mot nul (poids 0)
                    min_poids = poids

            self._d = min_poids
        return self._d

    def construire_controle(self) -> list[list[int]]:
        """
        Construit H à partir de G pour un code systématique.

        Forme systématique : G = [Iₖ | Pᵀ]ᵀ, soit :
          - Les k premières lignes de G forment I_k (bits de message)
          - Les n-k dernières lignes de G forment P (bits de parité)

        Construction : H = [P | I_{n-k}]
        Vérification : H × G = P × I_k + I_{n-k} × P = P + P = 0 dans F₂. ✓

        Précondition : les k premières lignes de G doivent former I_k.
        Si G n'est pas en forme systématique, fournir H explicitement au constructeur.
        """
        n_k = self._n - self._k
        matrice_p = self._G[
            self._k :
        ]  # Lignes k..n-1 de G = matrice de parité P (taille (n-k)×k)
        matrice_h = []

        for i in range(n_k):
            identite = [0] * n_k
            identite[i] = 1  # i-ème ligne de I_{n-k} : un 1 à la position i
            matrice_h.append(
                list(matrice_p[i]) + identite
            )  # Ligne de H = [ligne P | ligne identité]
        return matrice_h

    def __str__(self) -> str:
        return f"LinearCode(k={self._k}, n={self._n}, d={self._d or '?'})"
