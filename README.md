# Jeff

Bot Discord qui suit les parties League of Legends des joueurs enregistrés et les annonce, avec un petit roast.

## Commandes

| Commande | Effet |
| --- | --- |
| `/add riot_id:Pseudo#TAG membre:@quelqu'un` | Supervise un compte Riot et le lie à un membre du serveur, qui sera mentionné dans les annonces et les roasts. Les annonces arrivent dans le salon où la commande est lancée. Relancer la commande sur un compte déjà supervisé change le membre lié. |
| `/remove riot_id:Pseudo#TAG` | Arrête la supervision du compte et supprime son historique. Les comptes supervisés sont proposés à la saisie. |
| `/recap [periode:day\|week]` | Parties classées gagnées et perdues, et différentiel de LP : depuis minuit, heure de Paris (`day`, par défaut), ou sur 7 jours glissants (`week`). Le bot répond ensuite à son propre message pour roast les joueurs sous 30 % de winrate, files classées confondues. |
| `/leaderboard` | Classement Solo/Duo des joueurs du serveur. |

## Annonces automatiques

- **Début de partie** : le champion joué, avec une mention qui ne notifie pas le joueur. Une partie commencée depuis plus de 10 minutes n'est pas annoncée. Un joueur en mode streamer peut être invisible pour l'API : seule la fin de sa partie est alors annoncée.
- **Fin de partie** : résultat, KDA, LP, rang et roast, en mentionnant le joueur.

## Configuration

Fichier `.env` à la racine, jamais commité :

| Variable | Rôle |
| --- | --- |
| `DISCORD_TOKEN` | Token du bot Discord |
| `RIOT_API_KEY` | Clé API Riot |
| `RIOT_PLATFORM` | Serveur de jeu, `euw1` par défaut |
| `DATABASE_PATH` | Base SQLite, `data/jeff.db` par défaut |

Le bot s'invite avec les scopes `bot` et `applications.commands`, et les permissions « Voir les salons », « Envoyer des messages », « Joindre des fichiers », « Intégrer des liens » et « Voir les anciens messages ».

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
.venv/bin/playwright install --only-shell chromium
.venv/bin/python -m jeff
.venv/bin/python -m pytest
```

## Apparence des messages

Discord n'accepte ni CSS ni JavaScript dans les messages. Les annonces, `/recap` et `/leaderboard` sont donc des pages HTML/CSS (`jeff/templates/`) converties en images par Chromium (`render.py`), puis envoyées en pièce jointe. Pour changer le style, modifier `jeff/templates/style.css`. Si le rendu échoue, le bot envoie le même contenu dans un embed classique.

## Fonctionnement

Chaque minute, pour chaque joueur, `tracker.py` demande à Riot les parties récentes et traite celles absentes de la base, puis `live.py` regarde s'il est en partie. Cela fait au moins deux requêtes par joueur et par minute : avec la limite de 100 requêtes par 2 minutes d'une clé de développement ou Personal, compter 20 joueurs au maximum pour garder ce rythme.

Riot ne fournit pas les LP gagnés par partie : le bot compare le rang avant et après. En conséquence :

- les LP sont inconnus pour les parties antérieures au `/add`, et pour la première partie classée après les placements ;
- si plusieurs parties se terminent entre deux vérifications, le total est attribué à la dernière ;
- la perte de LP par inactivité est comptée avec la partie suivante.

Au `/add`, les parties classées des 7 derniers jours sont importées sans annonce. Les remakes sont ignorés. Après une coupure, les parties manquées sont enregistrées, mais seules celles de moins de 6 h sont annoncées.
