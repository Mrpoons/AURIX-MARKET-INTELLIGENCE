AURIX MARKET INTELLIGENCE — COCKPIT REFONDU

Cette livraison met à jour l'interface et ajoute une première analyse technique déterministe.
Elle conserve le flux MT5 centralisé sur le VPS PuPrime (XAUUSD.s). Les visiteurs du site
n'ont pas de connexion utilisateur et ne transmettent aucun identifiant MT5.

IMPORTANT
- L'analyse actuelle est un moteur technique déterministe (EMA20/50, RSI14, ATR14,
  momentum et bornes S/R récentes). Ce n'est pas encore une IA générative.
- PRIOR affiche explicitement que les données macro ne sont pas connectées.
- Le score est un score technique, jamais une probabilité de gain.
- Aucun ordre n'est envoyé. Le trading automatique est désactivé.
- Avant une diffusion publique, vérifier auprès de PuPrime les droits d'accès et de
  redistribution commerciale des cotations à des visiteurs tiers.

MISE EN PLACE SUR LE VPS
1. Arrêter Vite (Ctrl+C dans sa fenêtre).
2. Arrêter Uvicorn (Ctrl+C dans sa fenêtre).
3. Faire une copie de sauvegarde du dossier actuel.
4. Remplacer les fichiers du projet par ceux de cette archive, sans écraser .venv.
5. Dans une fenêtre PowerShell, depuis la racine du projet :
   .\.venv\Scripts\python.exe -m py_compile .\backend\main.py
   .\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
6. Dans une autre fenêtre :
   cd .\frontend
   npm run build
   npm run dev -- --host 0.0.0.0
7. Garder les deux fenêtres ouvertes pour les tests.

Vérifications
- http://127.0.0.1:8000/api/health
- http://127.0.0.1:8000/api/market/overview?limit=100
- http://127.0.0.1:8000/api/intelligence/analyze?timeframe=M5

Le frontend Vite relaie /api vers 127.0.0.1:8000. Ne pas exposer directement le port 8000.
Le port 3000 du serveur AURIX AI existant n'est pas modifié.
