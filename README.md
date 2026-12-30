# Jeff

Bot Discord qui suit les parties classées Solo/Duo de League of Legends des joueurs enregistrés et les annonce, avec un petit roast.

## Commandes

| Commande | Effet |
| --- | --- |
| `/add riot_id:Pseudo#TAG membre:@quelqu'un` | Supervise un compte Riot et le lie à un membre du serveur, qui sera mentionné dans les annonces et les roasts. Les annonces arrivent dans le salon où la commande est lancée. Relancer la commande sur un compte déjà supervisé change le membre lié. |
| `/remove riot_id:Pseudo#TAG` | Arrête la supervision du compte et supprime son historique. Les comptes supervisés sont proposés à la saisie. |
| `/recap [periode:day\|week]` | Parties Solo/Duo gagnées et perdues, et différentiel de LP : depuis minuit, heure de Paris (`day`, par défaut), ou sur 7 jours glissants (`week`). Le bot répond ensuite à son propre message pour roast les joueurs sous 30 % de winrate. |
| `/leaderboard` | Classement Solo/Duo des joueurs du serveur. |

## Annonces automatiques

Seules les parties classées Solo/Duo sont annoncées.

- **Début de partie** : le champion joué, avec une mention qui ne notifie pas le joueur. Une partie commencée depuis plus de 10 minutes n'est pas annoncée. Un joueur en mode streamer peut être invisible pour l'API : seule la fin de sa partie est alors annoncée.
- **Fin de partie** : résultat, KDA, LP, rang et roast, en mentionnant le joueur. Si le joueur a feed (défaite avec au moins 8 morts et un ratio KDA sous 2), le message contient aussi un `@here`.
- **Partie annulée** : un remake (joueur AFK au début) ou une partie interrompue par Riot est annoncé comme « Partie annulée », sans roast.
- **Récap quotidien** : chaque jour à 00:01, heure de Paris, le récap de la veille, avec les mêmes roasts que `/recap`. Il est posté dans le salon où le plus de joueurs du serveur ont été ajoutés. Si le bot est éteint à cette heure-là, le récap du jour est sauté. Une partie finie juste avant minuit peut y manquer, le temps que Riot la publie.

Toutes les phrases sont dans `jeff/roasts.py`, une liste par situation : en ajouter une ligne suffit.

## Configuration

Fichier `.env` à la racine, jamais commité :

| Variable | Rôle |
| --- | --- |
| `DISCORD_TOKEN` | Token du bot Discord |
| `RIOT_API_KEY` | Clé API Riot |
| `RIOT_PLATFORM` | Serveur de jeu, `euw1` par défaut |
| `DATABASE_PATH` | Base SQLite, `data/jeff.db` par défaut |

Le bot s'invite avec les scopes `bot` et `applications.commands`, et les permissions « Voir les salons », « Envoyer des messages », « Intégrer des liens », « Voir les anciens messages » et « Mentionner @everyone, @here et tous les rôles ».

Une clé Riot de développement expire après 24 h et se renouvelle à la main sur le [portail Riot](https://developer.riotgames.com) ; une clé Personal n'expire pas. Si la clé est refusée, le bot reste en ligne et prévient dans Discord. Après l'avoir changée dans `.env`, relancer `docker compose up -d`.

## Lancer le bot

```sh
docker compose up -d --build
docker compose logs -f
```

Le conteneur redémarre seul après un crash ou un reboot, et la base est conservée dans un volume.

Sans Docker :

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m jeff
.venv/bin/python -m pytest
```

## Fonctionnement

Chaque minute, pour chaque joueur, `tracker.py` demande à Riot les parties Solo/Duo récentes et traite celles absentes de la base, puis `live.py` regarde s'il est en partie. Cela fait au moins deux requêtes par joueur et par minute : avec la limite de 100 requêtes par 2 minutes d'une clé de développement ou Personal, compter 20 joueurs au maximum pour garder ce rythme.

Riot ne fournit pas les LP gagnés par partie : le bot compare le rang avant et après. En conséquence :

- les LP sont inconnus pour les parties antérieures au `/add`, et pour la première partie après les placements ;
- si plusieurs parties se terminent entre deux vérifications, le total est attribué à la dernière ;
- la perte de LP par inactivité est comptée avec la partie suivante.

Au `/add`, les parties Solo/Duo des 7 derniers jours sont importées sans annonce. Les parties annulées ne comptent ni comme victoire ni comme défaite dans `/recap`. Après une coupure, les parties manquées sont enregistrées, mais seules celles de moins de 6 h sont annoncées.
