import { IconRefresh, IconWifiOff } from './Icons'

export function OfflineBanner({ onRetry, retrying, onConfigure }) {
  return (
    <div className="offline-banner" role="alert">
      <IconWifiOff />
      <div className="offline-banner__text">
        <strong>Serveur inaccessible</strong>
        <span>Vérifiez votre connexion internet</span>
      </div>
      {onConfigure && (
        <button
          type="button"
          className="offline-banner__retry"
          onClick={onConfigure}
          aria-label="Configurer l'adresse du serveur"
        >
          Configurer
        </button>
      )}
      <button
        type="button"
        className="offline-banner__retry"
        onClick={onRetry}
        disabled={retrying}
        aria-label="Réessayer la connexion"
      >
        <IconRefresh />
        {retrying ? '…' : 'Réessayer'}
      </button>
    </div>
  )
}
