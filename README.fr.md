# IoT Anomaly Detection Research

[English version](README.md)

Une comparaison de trois détecteurs d'anomalies non supervisés, le **Z-score**, l'**Isolation Forest** et un **Autoencodeur**, sur des données de température et de vibration issues d'un prototype de lakehouse en streaming à ressources limitées (Kafka, Spark Structured Streaming, Delta Lake) pour la maintenance prédictive. L'étude reproduit aussi la comparaison de l'article de Rinaldi et Sary (2026) et teste les méthodes sur le jeu de données réel SKAB.

Projet du cours « Data Analytics for IoT » (IDS5), FST, novembre 2026. Auteur : Abderrahmen Elloumi. Encadré par M. Moez Hizem.

- Rapport (anglais) : [`report/report-en.pdf`](report/report-en.pdf)
- Rapport (français) : [`report/report-fr.pdf`](report/report-fr.pdf)
- Protocole de recherche, figé avant tout résultat, avec son journal des modifications : [`docs/research-protocol.md`](docs/research-protocol.md) (en anglais)

## Questions de recherche

- **QR1, qualité de détection (mesurée).** Dans quelle mesure chaque méthode détecte-t-elle les anomalies, globalement et par type d'anomalie (globale ou subtile) ?
- **QR2, coût de calcul (mesuré).** Temps d'entraînement, temps d'inférence, mémoire et taille du modèle sur le même ordinateur portable.
- **QR3, coût d'intégration (discuté).** Quelle est la difficulté d'intégrer chaque méthode dans la pile du prototype ?

## Résultats en bref

- **Reproduction (partie A).** Les principaux chiffres de Rinaldi et Sary sont reproduits sur les données de roulements CWRU. Leurs taux de fausses alertes sont optimistes, car l'article évalue sur ses propres lignes d'entraînement, et le résultat plus faible de l'Autoencodeur vient très probablement d'un choix de mise à l'échelle non publié.
- **Expérience propre (partie B).** La détection tourne en traitement par lots sur les tables Delta écrites par le pipeline de streaming du prototype, avec trois graines et des réglages choisis sur une partie de validation uniquement. Les méthodes classent les fenêtres à peu près aussi bien (ROC-AUC de 0,81 à 0,83). Toutes détectent chaque pic et presque chaque dérive forte ; aucune ne détecte de façon fiable une dérive subtile qui reste dans la plage normale. Elles diffèrent nettement en coût et en effort d'intégration, où le Z-score est le moins coûteux.
- **Données réelles (SKAB).** Avec deux capteurs, aucune méthode ne fait beaucoup mieux que le hasard.
- Le test sépare faiblement les méthodes : le résultat est un tableau de compromis, pas un gagnant.

La détection n'a pas tourné sur le flux : les détecteurs s'exécutent en traitement par lots sur les tables produites par le pipeline de streaming.

## Organisation du dépôt

| Chemin | Contenu |
|---|---|
| `report/` | Rapport final, en anglais et en français (PDF). |
| `docs/research-protocol.md` | Le protocole, figé le 2026-11-14, et chaque modification ultérieure avec sa date et sa raison (section 9). |
| `experiments/part_a/` | Partie A : reproduction de Rinaldi et Sary sur CWRU (exécution A1 telle qu'écrite, A2 corrigée). |
| `experiments/part_b/` | Partie B : exécutions du pipeline, fenêtres, détecteurs, réglage, test et mesure des coûts. |
| `experiments/skab/` | Extension SKAB : fenêtres, réglage et test sur données réelles. |
| `experiments/results/` | Tous les tableaux et figures du rapport, écrits uniquement par `experiments/make_report_assets.py`. |
| `experiments/data/cwru/` | Le fichier de caractéristiques CWRU utilisé par la partie A (avec sa source et sa licence). |
| `factorypulse/v1.0.2-research.patch` | Les modifications du simulateur utilisées dans la partie B, sous forme de patch sur FactoryPulse v1.0.2. |

## Version du simulateur

La partie B utilise le prototype [FactoryPulse](https://github.com/AbderrahmenElloumi/FactoryPulse) dans sa version **v1.0.2** (commit `a1a0469`), avec le patch [`factorypulse/v1.0.2-research.patch`](factorypulse/v1.0.2-research.patch) appliqué. Le patch ajoute trois éléments au simulateur et au producteur, sans changer le contrat des événements :

- un fichier d'étiquettes séparé qui donne la vérité terrain de chaque événement injecté (`run_id`, `event_id`, `anomaly_kind`, `anomaly_id`, `position`, `length`), écrit par le simulateur avec `--labels-out` et par le producteur dans MinIO sous `labels/` ;
- un nouveau type d'anomalie, la dérive subtile : une mesure saine plus un décalage qui croît linéairement jusqu'à 2 écarts-types du bruit sur 40 à 80 mesures, plafonné à la plage nominale ;
- des réglages pour la part d'anomalies et la répartition des types.

Avec les réglages par défaut, la sortie du simulateur est identique octet pour octet à celle de v1.0.2. Pour reconstruire le simulateur exact :

```sh
git clone https://github.com/AbderrahmenElloumi/FactoryPulse.git
cd FactoryPulse
git checkout v1.0.2
git apply ../IoT-Anomaly-Detection-Research/factorypulse/v1.0.2-research.patch
```

Les enregistrements d'exécution `experiments/part_b/data/runs/pipeline-seed-*.json` citent le commit `58ea940` sur une branche `research`. Ce commit est v1.0.2 avec ce patch (même arbre git, `de5fc0ab`) ; il n'a pas été publié.

## Reproduire les résultats

Chaque exécution utilise des graines fixes et tourne dans Docker avec des versions figées (`requirements.txt` dans chaque dossier), limitée à 2 CPU, 2 Go de mémoire et un thread. Le matériel et les versions des exécutions enregistrées sont dans `experiments/results/environment.md`. Remplacez `<abs path>` par le chemin absolu de `experiments/`.

### Partie A : reproduction sur CWRU

```sh
cd experiments
docker build -t ida-part-a:1 part_a
docker run --rm --cpus=2 --memory=2g -v "<abs path>/data/cwru:/data:ro" -v "<abs path>/part_a/results:/out" ida-part-a:1 --data /data/feature_time_48k_2048_load_1.csv --out /out
docker run --rm -v "<abs path>/part_a:/w" --entrypoint python ida-part-a:1 /w/summarize.py --runs /w/results/runs.csv --out /w/results/replication_table.md
```

L'exécution complète dure environ 16 secondes ; deux exécutions ont donné un `runs.csv` identique octet pour octet. Diagnostic de la dispersion de l'Autoencodeur : `diagnose_ae_spread.py` (même image, même montage des données).

### Partie B : pipeline et détecteurs

1. Placez FactoryPulse (v1.0.2 avec le patch, voir ci-dessus) à côté de ce dépôt, dans un dossier nommé `FactoryPulse`, et suivez sa propre installation.
2. Exécutions du pipeline, une par graine (simulateur, Kafka, Spark Structured Streaming, table Delta, fusion par lots, export de la table et des étiquettes) : `bash experiments/part_b/run_pipeline.sh 0 1 2`. Les exports bruts ne sont pas dans ce dépôt ; les enregistrements d'exécution, les journaux et les sommes de contrôle sont dans `experiments/part_b/data/runs/`.
3. Construisez l'image une fois avec `docker build -t ida-part-b:2 experiments/part_b`. Son point d'entrée est `python`, donc chaque étape s'exécute avec `docker run --rm --cpus=2 --memory=2g -v "<abs path>/part_b:/work" ida-part-b:2 <script> <arguments>` :
   - `build_windows.py --data data --seeds 0 1 2 --lengths 10 20 40` (les fenêtres obtenues sont incluses dans `data/windows/`) ;
   - `tune.py --windows data/windows --out results` (partie de validation uniquement) ;
   - `evaluate_test.py --windows data/windows --results results` (une seule exécution de test aux réglages choisis) ;
   - `cost.py --windows data/windows --results results` ;
   - `integration_facts.py sizes` et `integration_facts.py spark`.

### Extension SKAB

Les données brutes SKAB ne sont pas incluses. Clonez [`waico/SKAB`](https://github.com/waico/SKAB) au commit `b2c0d46c2971dcbfe71e26087b6d231998bb91c2`, puis lancez ces étapes dans l'image `ida-part-b:2`, avec `experiments/skab/` monté sur `/work` et le clone SKAB monté en lecture seule (par exemple sur `/skab`) :

```sh
build_windows_skab.py --data /skab/data --out data --results results
tune_skab.py --windows data --out results
evaluate_test_skab.py --windows data --results results
```

### Tableaux et figures du rapport

```sh
cd experiments
docker build -t ida-report:1 -f report.Dockerfile .
docker run --rm -v "<abs path>:/work" ida-report:1 make_report_assets.py --root . --out results
```

## Choix de la partie A

Rinaldi et Sary laissent plusieurs choix ouverts. Chacun a été fixé le 2026-11-14, avant tout résultat, sauf mention contraire. L'exécution A1 suit l'article tel qu'il est écrit ; les variantes « vérification » sont rapportées à côté comme tests de sensibilité.

| Point | Choix |
|---|---|
| Lignes sur lesquelles le normaliseur est ajusté | A1 : les 2 300 lignes (ordre des phrases de l'article). Vérification : les 230 lignes Normal. |
| Graines aléatoires | Graines 0 à 9 pour l'Isolation Forest et l'Autoencodeur. Moyenne ± écart-type d'échantillon (n − 1) et graine 0 rapportées. |
| Bibliothèques et versions | PyTorch 2.5.1 (CPU), scikit-learn 1.5.2, NumPy 2.1.3, pandas 2.2.3, Python 3.11 dans Docker (`python:3.11-slim`). |
| Réglages de l'Isolation Forest non précisés | Valeurs par défaut de scikit-learn : `max_samples='auto'` (230 avec 230 lignes), `max_features=1.0`, `bootstrap=False`. Anomalie = `predict == -1`. |
| Détails d'entraînement de l'Autoencodeur | Valeurs par défaut de Keras reproduites dans PyTorch : poids Glorot uniformes, biais nuls, Adam lr 0,001, betas (0,9 ; 0,999), eps 1e-7, mélange à chaque époque, dernier lot partiel conservé, pas d'arrêt anticipé. A1 : pas de partie de validation. Vérification : `validation_split=0.2`, à la manière de Keras. |
| Score pour la ROC-AUC | Z-score : max \|Z\| (indiqué par l'article). Isolation Forest : `-score_samples`. Autoencodeur : erreur de reconstruction. |
| Erreur de reconstruction | Moyenne des 9 erreurs au carré par ligne. Percentile : interpolation linéaire de NumPy. |
| Comparaison au seuil | Stricte : anomalie si erreur > seuil. Isolation Forest : règle de scikit-learn. |
| Balayage de sensibilité | Non reproduit. |
| Nettoyage des lignes | Aucun nécessaire (ni doublons, ni valeurs manquantes). Ordre des lignes conservé. |
| Évaluation sur les données d'entraînement | Conservée dans A1 (comme écrit) ; supprimée dans A2. |
| Quelle exécution donne le tableau II de l'article | Impossible à savoir. Comparaison avec l'exécution unique (tableau II) et avec la moyenne sur 10 graines (tableau III). |
| Matériel | Docker Desktop sur WSL2, x86_64, 2 CPU et 2 Go ; PyTorch et BLAS limités à 1 thread. Enregistrement : `experiments/part_a/results/run_meta.json`. |
| Écart-type du Z-score | A1 : division par n (comme `StandardScaler`). Vérification : division par n − 1. |

**Contrôle des données.** `feature_time_48k_2048_load_1.csv`, 394 932 octets, 2 300 lignes, 9 caractéristiques (`max, min, mean, sd, rms, skewness, kurtosis, crest, form`), colonne d'étiquette `fault`, 10 classes de 230. Ni valeurs manquantes, ni doublons.

**Exécution A2 (corrigée).** Prise à la lettre, « le jeu de test exclut les lignes d'entraînement » ne laisse aucune ligne Normal à tester. A2 utilise une validation croisée en 5 blocs sur les 230 lignes Normal : 5 blocs consécutifs de 46 ; chaque pli s'entraîne sur 184 lignes et teste sur le bloc retenu plus les 2 070 lignes de défaut. Le normaliseur est ajusté sur les seules lignes d'entraînement de chaque pli.

**Critères de réussite (fixés avant les résultats).** Z-score et Isolation Forest : faux positifs et anomalies manquées à 3 lignes près de ceux de l'article (9 et 23 faux positifs, 0 manquée) ; l'Isolation Forest est jugée sur sa moyenne sur 10 graines. Autoencodeur : exactitude moyenne sur 10 graines à 0,03 près de 0,8843.

**Ajouté après les premiers résultats.** Un tableau du taux de fausses alertes et du rappel qui compare A1 et A2 (leurs jeux de test ont des proportions de classes différentes, donc l'exactitude et la précision ne sont pas comparables) ; et un diagnostic de la dispersion de l'Autoencodeur (graines 0 et 9 à 100 et 150 époques, graines supplémentaires 10 à 59), qui explique seulement l'écart : les chiffres rapportés utilisent toujours les graines 0 à 9 et 50 époques.

## Données et licences

- **Code :** licence MIT. **Texte, rapport et figures :** CC BY 4.0. Voir [`LICENSE`](LICENSE).
- **CWRU :** `experiments/data/cwru/feature_time_48k_2048_load_1.csv` provient du jeu de données Kaggle `brjapon/cwru-bearing-datasets` (CC BY-SA 4.0), dérivé du Bearing Data Center de la Case Western Reserve University. Il garde sa propre licence.
- **SKAB :** Katser et Kozitsin (2020), https://doi.org/10.34740/KAGGLE/DSV/1693952, GitHub `waico/SKAB` (GPL-3.0). Les fichiers de fenêtres de `experiments/skab/data/` en sont dérivés et sont distribués sous GPL-3.0 ; voir `experiments/skab/data/NOTICE.md`.
- **Rinaldi et Sary (2026)**, Machine Learning for Motor Predictive Maintenance: A Comparative Study of Isolation Forest, Autoencoder, and Z-score. Jurnal Elkolind, 13(2), 337–350. https://doi.org/10.33795/elkolind.v13i2.10152. L'article lui-même n'est pas inclus.

## Utilisation d'outils d'IA

Claude (Anthropic) a été utilisé comme assistant pour automatiser des tâches répétitives ou longues : recherche et vérification des sources bibliographiques, rédaction et traduction du rapport (de l'anglais vers le français), production des figures et revue par les pairs simulée du brouillon. Il a aussi aidé à écrire et à déboguer le code des expériences. Les questions de recherche, le protocole, les méthodes et l'interprétation des résultats ont été décidés et vérifiés par l'auteur.
