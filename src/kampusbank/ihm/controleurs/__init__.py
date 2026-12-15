"""Contrôleurs (le "C" de MVC).

Un contrôleur :
1. crée les vues et leur donne les fonctions à appeler quand l'utilisateur agit ;
2. reçoit les saisies, les convertit si besoin (dates) et appelle les SERVICES ;
3. attrape les erreurs métier (KampusBankError) et demande à la vue d'afficher
   leur message (EC4) ;
4. choisit l'écran suivant.

Les contrôleurs ne contiennent pas de règle de gestion : elles sont toutes dans
les services et le domaine.
"""
