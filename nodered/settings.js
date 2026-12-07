/**
 * Fichier settings.js de Node-RED (projet Smart Home)
 *
 * Les secrets ne sont PAS écrits ici : ils viennent du fichier .env
 * via les variables d'environnement du conteneur Docker :
 *   NR_ADMIN_USER, NR_ADMIN_PASSWORD, NR_CREDENTIAL_SECRET
 *
 * Doc : https://nodered.org/docs/user-guide/runtime/configuration
 **/

// --- Sécurité : hash bcrypt du mot de passe admin, calculé au démarrage ---
const bcrypt = require('bcryptjs');
const adminHash = bcrypt.hashSync(process.env.NR_ADMIN_PASSWORD, 8);

module.exports = {

/*******************************************************************************
 * Sécurité (authentification obligatoire)
 ******************************************************************************/

    /** Clé de chiffrement des credentials stockés dans flows_cred.json.
     * Une fois définie, ne plus la changer (sinon les credentials sont perdus). */
    credentialSecret: process.env.NR_CREDENTIAL_SECRET,

    /** Protège l'éditeur Node-RED et l'API d'administration */
    adminAuth: {
        type: "credentials",
        users: [{
            username: process.env.NR_ADMIN_USER,
            password: adminHash,
            permissions: "*"
        }]
    },

    /** Protège les endpoints HTTP des nœuds, dont le dashboard (/dashboard) */
    httpNodeAuth: { user: process.env.NR_ADMIN_USER, pass: adminHash },

/*******************************************************************************
 * Fichiers de flows et répertoire utilisateur
 ******************************************************************************/

    /** Fichier contenant les flows */
    flowFile: 'flows.json',

    /** JSON des flows formaté sur plusieurs lignes (pratique avec Git) */
    flowFilePretty: true,

/*******************************************************************************
 * Serveur
 ******************************************************************************/

    /** Port d'écoute de Node-RED */
    uiPort: process.env.PORT || 1880,

/*******************************************************************************
 * Runtime
 ******************************************************************************/

    diagnostics: {
        enabled: true,
        ui: true,
    },

    runtimeState: {
        enabled: false,
        ui: false,
    },

    logging: {
        console: {
            level: "info",
            metrics: false,
            audit: false
        }
    },

    exportGlobalContextKeys: false,

    externalModules: {
    },

/*******************************************************************************
 * Éditeur
 ******************************************************************************/

    editorTheme: {
        palette: {
        },

        projects: {
            enabled: false,
            workflow: {
                mode: "manual"
            }
        },

        codeEditor: {
            lib: "monaco",
            options: {
            }
        },

        markdownEditor: {
            mermaid: {
                enabled: true
            }
        },
    },

/*******************************************************************************
 * Nœuds
 ******************************************************************************/

    /** Permet au nœud Function de charger des modules npm */
    functionExternalModules: true,

    /** Timeout du nœud Function (0 = aucun) */
    functionTimeout: 0,

    functionGlobalContext: {
    },

    debugMaxLength: 1000,

    /** Reconnexion MQTT toutes les 15 s si le broker est indisponible */
    mqttReconnectTime: 15000,

    serialReconnectTime: 15000,
}