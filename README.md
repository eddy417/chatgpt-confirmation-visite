![Ariane Academy](ariane.svg)

# Confirmation de visite

Chaque jour à **18 h**, préparez les confirmations des visites du lendemain à partir de Google Agenda. Sur Mac, Codex peut ouvrir **Messages** si votre configuration le permet. Le premier essai reste dans ChatGPT. Aucun tableau Google Sheets à créer.

Le bouton du guide PDF vous amène au message ci-dessous. Copiez-le dans l’application de bureau ChatGPT sur votre Mac, dans un projet local avec Codex.

**À préparer** — Agenda professionnel, coordonnées du visiteur et canal SMS ou mail testé.

## Démarrage

Dans votre projet privé « Mon assistant immobilier », vérifiez les connexions et préparez [Mon profil conseiller](https://github.com/eddy417/chatgpt-mon-profil). Ouvrez ensuite une nouvelle conversation pour cet outil. Choisissez entre utilisation à la demande, préparation avec validation et exécution automatique selon les accès testés.

## Message à copier dans ChatGPT

```text
Aide-moi à configurer chaque jour à 18 h les rappels des visites du lendemain avec Google Agenda et Messages sur mon Mac, sans Google Sheets. Guide-moi une étape à la fois. Commence en aperçu dans la conversation. Vérifie que mon environnement permet le contrôle du Mac et le journal local avant de proposer un envoi. Lis https://raw.githubusercontent.com/eddy417/chatgpt-confirmation-visite/main/INSTALL.md et suis le guide. Si tu ne peux pas le lire, demande-moi de coller INSTALL.md. Lis le profil conseiller validé du projet. Si tu ne le trouves pas, demande sa version à jour ou propose https://github.com/eddy417/chatgpt-mon-profil avant de continuer. Utilise seulement les champs utiles. Pose une seule question à la fois, attends ma réponse et propose un choix conseillé. Réutilise les réponses connues. Fais-moi choisir le niveau d’autonomie. Teste sur le cas fictif avant toute activation. Ne publie rien sur GitHub et ne fais aucun envoi pendant la configuration.
```

Si le lien ne s’ouvre pas dans ChatGPT, copiez le contenu du [guide d’installation](INSTALL.md) dans la même conversation. Gardez vos réponses privées.

## Avant de programmer le rappel

1. Vérifiez que vous pouvez écrire à un téléphone Android depuis Messages sur votre Mac. Votre iPhone doit être allumé, connecté au réseau et associé au même compte Apple. Vérifiez [le transfert de SMS](https://support.apple.com/fr-fr/102545). Messages choisit entre iMessage, RCS et SMS selon le destinataire et votre configuration.
2. Dans Google Agenda, indiquez clairement le visiteur et le point de rencontre autorisé. Par exemple, utilisez le titre « Visite immobilière » et trois champs distincts dans la description privée de l’événement. Évitez les informations confidentielles dans les événements partagés.
   ```text
   Prénom visiteur = Camille
   Mobile visiteur = [numéro à vérifier]
   Point de rencontre = devant la mairie
   ```
3. Demandez « Montre-moi les rappels prévus pour demain sans rien envoyer ». Vérifiez le nom, le numéro, l’heure et le lieu.
4. Si vous voulez tester l’envoi, créez une visite d’essai avec votre propre numéro. Autorisez ce test séparément. Attendez de l’avoir reçu avant tout essai avec un client.

**Exemple de message**

> Bonjour Camille, je vous confirme notre visite de demain 28/03 à 16h00. Point de rencontre : devant la mairie. Pouvez-vous me confirmer votre présence ? Alex

## Choisir le fonctionnement

- **Aperçu** — Vous lancez la vérification dans ChatGPT.
- **Avec validation** — À 18 h, vous vérifiez les messages avant tout envoi.
- **Automatique** — Après les tests et votre autorisation, seuls les rappels convenus peuvent partir. Si une confirmation reste nécessaire sur le Mac, gardez le mode avec validation.

Le module Mac couvre les visites individuelles du lendemain, les mobiles français en 06 et 07 et le fuseau de Paris. Gardez le Mac éveillé et ChatGPT ouvert. Après 19 h, vérifiez manuellement les rappels manqués. Pour arrêter, mettez la tâche en pause dans ChatGPT. Les changements après un envoi restent à traiter séparément.

[Voir le module Mac](rappel-visite-mac/SKILL.md) · [Contrôle du Mac](https://developers.openai.com/codex/app/computer-use/) · [Planification locale](https://developers.openai.com/codex/app/automations/)

## Autre option pour un rappel deux heures avant

Une visite à 14 h est décalée à 16 h avant le rappel de deux heures. Une autre est annulée.

**Ce que vous devez obtenir** — Un seul rappel à 14 h pour la visite de 16 h. Exemple « Bonjour, je vous confirme notre visite à 16 h devant la mairie. À tout à l’heure ! »

Ensuite, essayez « Vérifie les visites à confirmer »

Ce dépôt fournit des instructions à personnaliser. Il n’active aucun accès ni envoi à lui seul. [Projets ChatGPT](https://help.openai.com/en/articles/10169521) · [Tâches planifiées](https://help.openai.com/en/articles/10291617)
