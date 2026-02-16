# 🔧 Guide d'Installation et Dépannage

## ❌ Problème : "ModuleNotFoundError"

Si tu vois cette erreur :
```
ModuleNotFoundError: No module named 'prompt_builder_structures'
```

**Cause** : Les fichiers Python ne sont pas tous au même endroit.

---

## ✅ Solution 1 : Version Standalone (RECOMMANDÉ)

### Fichier Unique - Aucune Dépendance

**1. Télécharge UN SEUL fichier :**
```
prompt_builder_standalone.py
```

**2. Lance-le directement :**
```bash
python prompt_builder_standalone.py --demo
```

✅ **Ça marche immédiatement !**

---

## ✅ Solution 2 : Version Complète (Avec tous les modules)

Si tu veux utiliser la version complète avec tous les fichiers séparés :

### Structure Requise

Tous ces fichiers doivent être **dans le même dossier** :

```
mon_dossier/
├── prompt_builder_structures.py
├── prompt_builder_core.py
├── prompt_builder_template.py
├── example_usage.py
└── integrate_prompt_builder.py
```

### Installation

**Méthode A : Copier manuellement**

1. Télécharge TOUS les fichiers `.py`
2. Mets-les dans le même dossier
3. Ouvre le terminal dans ce dossier
4. Lance :
   ```bash
   python integrate_prompt_builder.py --demo
   ```

**Méthode B : Créer un package Python**

1. Crée cette structure :
   ```
   prompt_builder/
   ├── __init__.py          (fichier vide)
   ├── structures.py        (rename prompt_builder_structures.py)
   ├── core.py              (rename prompt_builder_core.py)
   ├── template.py          (rename prompt_builder_template.py)
   └── cli.py               (rename integrate_prompt_builder.py)
   ```

2. Modifie les imports dans cli.py :
   ```python
   # Au lieu de :
   from prompt_builder_structures import ...
   
   # Utilise :
   from .structures import ...
   from .core import ...
   from .template import ...
   ```

3. Lance :
   ```bash
   python -m prompt_builder.cli --demo
   ```

---

## 🚀 Utilisation Recommandée : Version Standalone

### Mode Démo

```bash
python prompt_builder_standalone.py --demo
```

**Résultat** : Génère `prompt.txt` avec des données de test

### Avec Tes Données

```bash
python prompt_builder_standalone.py \
  --pipeline-dir /chemin/vers/output \
  --page-id ma_page \
  --output mon_prompt.txt
```

---

## 📁 Format des Fichiers JSON Attendus

Ton pipeline doit produire 5 fichiers JSON :

### 1. `ma_page_metadata.json`
```json
{
  "url": "https://example.com/login",
  "title": "Login Page",
  "purpose": "User authentication",
  "framework": "React"
}
```

### 2. `ma_page_dom.json`
```json
{
  "elements": [
    {
      "tag": "input",
      "id": "email",
      "data-testid": "email-field",
      "interactive": true
    }
  ]
}
```

### 3. `ma_page_states.json`
```json
{
  "states": [
    {
      "id": "state_001",
      "trigger": "click login",
      "changes": ["Redirect"],
      "url_change": "/dashboard"
    }
  ]
}
```

### 4. `ma_page_interactions.json`
```json
{
  "interactions": [
    {
      "id": "int_001",
      "selector": "[data-testid='email-field']",
      "action": "type",
      "value": "user@example.com",
      "expected": "Email filled"
    }
  ]
}
```

### 5. `ma_page_flows.json`
```json
{
  "flows": [
    {
      "id": "flow_001",
      "type": "authentication",
      "name": "Login",
      "step_ids": ["int_001", "int_002", "int_003"],
      "entry": "https://example.com/login",
      "exit": "User on dashboard"
    }
  ]
}
```

---

## 🐛 Dépannage

### Erreur : "No such file or directory"

**Cause** : Tu n'es pas dans le bon dossier

**Solution** :
```bash
# Navigue vers le dossier contenant le script
cd C:\chemin\vers\ton\dossier

# Vérifie que le fichier est là
dir prompt_builder_standalone.py

# Lance
python prompt_builder_standalone.py --demo
```

### Erreur : "Python n'est pas reconnu"

**Cause** : Python n'est pas installé ou pas dans le PATH

**Solution** :
1. Télécharge Python 3.9+ depuis python.org
2. Coche "Add Python to PATH" pendant l'installation
3. Redémarre le terminal

### Erreur : "json.decoder.JSONDecodeError"

**Cause** : Un de tes fichiers JSON est mal formaté

**Solution** :
1. Vérifie la syntaxe JSON avec un validateur (jsonlint.com)
2. Vérifie qu'il n'y a pas de virgules en trop
3. Vérifie que toutes les guillemets sont fermés

---

## ✅ Checklist de Vérification

Avant d'utiliser l'outil, vérifie :

- [ ] Python 3.9+ installé (`python --version`)
- [ ] Fichier `prompt_builder_standalone.py` téléchargé
- [ ] Terminal ouvert dans le bon dossier
- [ ] Test démo fonctionne (`python prompt_builder_standalone.py --demo`)
- [ ] Fichiers JSON au bon format (si tu utilises tes données)

---

## 🎯 Commandes Rapides

```bash
# Tester que ça marche
python prompt_builder_standalone.py --demo

# Voir le résultat
type prompt.txt          # Windows
cat prompt.txt           # Linux/Mac

# Avec tes données
python prompt_builder_standalone.py --pipeline-dir output/ --page-id login --output login_prompt.txt

# Aide
python prompt_builder_standalone.py --help
```

---

## 📞 Si Ça Ne Marche Toujours Pas

Envoie-moi :
1. La commande exacte que tu as lancée
2. L'erreur complète
3. Le résultat de `python --version`
4. Le résultat de `dir` ou `ls` dans ton dossier

Je t'aiderai à résoudre le problème ! 🚀
