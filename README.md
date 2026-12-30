# Outil d'actualité quotidienne – Shoreline Talent

Chaque matin, l'outil lit la presse, choisit une actualité économique ou géopolitique, rédige l'article en français et en anglais, et trouve une photo libre. Il vous prépare une page prête à copier dans WordPress. Il tourne sur GitHub, sans ordinateur allumé et sans abonnement à Claude.

**Cycle :** 2 jours d'international, puis 1 jour de national (départ : `debut_cycle` dans `config.json`).

## Votre journée

1. Vers 7h17 (heure de Madagascar, parfois avec du retard), une page arrive dans l'onglet **[Issues](../../issues)**. GitHub vous prévient aussi par e-mail, selon vos réglages.
   La version la plus confortable, avec les 10 derniers articles, est sur **https://favalonirina-arch.github.io/shoreline-actu/**.
2. Relisez l'article : les faits, les chiffres, l'orthographe.
3. Téléchargez la photo, puis copiez le titre et le texte dans WordPress avec les boutons **Copier**. Publiez.
4. Réseaux sociaux :
   - **avec la clé Buffer**, l'outil repère votre article anglais (catégorie News) et l'annonce en anglais, avec la photo, en général dans les 2 minutes qui suivent la publication. Relisez donc bien avant de publier ;
   - **sans clé**, copiez les textes dans Buffer.

L'annonce automatique fonctionne même si vous retouchez l'article. Si vous le réécrivez presque entièrement, l'outil ne le reconnaît plus.

## Photos

L'outil cherche des photos **CC0 ou du domaine public** (Wikimedia Commons, Openverse) et garde la plus adaptée. Il y a **toujours une image** : une photo du sujet, sinon du pays, sinon une photo générale, et en tout dernier recours un visuel « News » créé par l'outil. La photo ne vous plaît pas ? Lancez `photo` (voir plus bas) pour en avoir une autre. Il la réduit à 800 × 420 pixels et environ 80 Ko. Une licence libre ne couvre pas le droit à l'image des personnes : regardez la photo avant de publier.

## Clés

À ajouter dans **Settings > Secrets and variables > Actions**, jamais par message ni dans un fichier.

| Secret | Utilité | Où l'obtenir |
|---|---|---|
| `GEMINI_API_KEY` | Rédaction (obligatoire) | aistudio.google.com/apikey |
| `BUFFER_API_KEY` | Annonces automatiques | publish.buffer.com/settings/api, droits `account:read`, `posts:read`, `posts:write`, `assets:read`, `assets:write` |
| `PEXELS_API_KEY` | Plus de photos (facultatif) | pexels.com/api ; photos gratuites, sous la licence de Pexels |

Si Buffer contient plusieurs comptes du même réseau, indiquez le nom ou le type (`page`, `profile`) du bon dans `config.json`, à la ligne `buffer > canaux`.

## Lancer à la main

Onglet **Actions > Actualité quotidienne > Run workflow** : `jour` (page du jour), `photo` (cherche une autre photo pour le dernier article), `essai` (aperçu sans rien créer), `guet` (surveille le site et annonce dès la publication), `suivi` (un seul contrôle), `sources` (vérifie les journaux et les photos), `buffer` (vérifie les comptes Buffer sans publier).
