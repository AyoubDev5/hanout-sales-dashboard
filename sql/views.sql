-- Business questions for Hanout El Haj, one view each.
-- The dashboard only reads these views.

DROP VIEW IF EXISTS v_ventes;
DROP VIEW IF EXISTS v_ventes_mois;
DROP VIEW IF EXISTS v_top_produits;
DROP VIEW IF EXISTS v_top_clients;
DROP VIEW IF EXISTS v_credit;
DROP VIEW IF EXISTS v_jour_semaine;
DROP VIEW IF EXISTS v_villes;

-- Base: one row per sale with readable names
CREATE VIEW v_ventes AS
SELECT o.jour,
       substr(o.jour, 1, 7) AS mois,
       c.nom                AS client,
       c.ville,
       p.nom                AS produit,
       o.quantite,
       o.montant,
       o.paiement
FROM ventes o
JOIN clients  c ON c.id = o.client_id
JOIN produits p ON p.id = o.produit_id;

-- 1. How much did we sell each month?
CREATE VIEW v_ventes_mois AS
SELECT mois, SUM(montant) AS ventes, COUNT(*) AS commandes
FROM v_ventes
GROUP BY mois
ORDER BY mois;

-- 2. Which products bring the most money?
CREATE VIEW v_top_produits AS
SELECT produit, SUM(montant) AS ventes, SUM(quantite) AS quantite
FROM v_ventes
GROUP BY produit
ORDER BY ventes DESC;

-- 3. Who are the best clients, and what share of sales do they make?
CREATE VIEW v_top_clients AS
SELECT client, ville, SUM(montant) AS ventes,
       SUM(montant) / (SELECT SUM(montant) FROM v_ventes) AS part
FROM v_ventes
GROUP BY client, ville
ORDER BY ventes DESC;

-- 4. Sales on credit (the "carnet"), per client
CREATE VIEW v_credit AS
SELECT client, SUM(montant) AS ventes_carnet
FROM v_ventes
WHERE paiement = 'carnet'
GROUP BY client
ORDER BY ventes_carnet DESC;

-- 5. Which day of the week sells the most?
CREATE VIEW v_jour_semaine AS
SELECT CAST(strftime('%w', jour) AS INTEGER) AS jour_num,
       CASE strftime('%w', jour)
            WHEN '0' THEN 'Sunday'   WHEN '1' THEN 'Monday' WHEN '2' THEN 'Tuesday'
            WHEN '3' THEN 'Wednesday' WHEN '4' THEN 'Thursday' WHEN '5' THEN 'Friday'
            ELSE 'Saturday' END AS jour_nom,
       SUM(montant) AS ventes
FROM v_ventes
GROUP BY jour_num
ORDER BY jour_num;

-- 6. Sales per city
CREATE VIEW v_villes AS
SELECT ville, SUM(montant) AS ventes,
       COUNT(DISTINCT CASE WHEN client <> 'unknown' THEN client END) AS clients  -- named clients only
FROM v_ventes
GROUP BY ville
ORDER BY ventes DESC;
