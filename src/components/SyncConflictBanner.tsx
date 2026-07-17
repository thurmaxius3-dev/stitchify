import { useStore } from '../store';

/**
 * Shown when this device and the cloud both advanced a project independently.
 * The sync layer refuses to silently overwrite either side and has already
 * written an automatic device backup of the local copy. The user chooses which
 * version wins; nothing is discarded without an explicit choice.
 */
export function SyncConflictBanner() {
  const conflict     = useStore((s) => s.syncConflict);
  const keepLocal    = useStore((s) => s.resolveSyncConflictKeepLocal);
  const useCloud     = useStore((s) => s.resolveSyncConflictUseCloud);
  const dismiss      = useStore((s) => s.dismissSyncConflict);

  if (!conflict) return null;

  return (
    <div className="absolute inset-0 z-40 flex items-center justify-center pointer-events-none px-6">
      <div
        className="pointer-events-auto w-full max-w-sm rounded-2xl shadow-2xl p-6 flex flex-col gap-4"
        style={{ background: '#1a0533', color: '#fff', border: '1px solid rgba(255,255,255,0.12)' }}
      >
        <div className="text-3xl text-center">⚠️</div>

        <div className="text-center">
          <p className="text-base font-semibold">Sync conflict detected</p>
          <p className="text-xs mt-1.5" style={{ color: 'rgba(255,255,255,0.6)' }}>
            This device and another device both changed this pattern since they
            were last in sync. Your current progress here was <strong>not</strong> overwritten,
            and a backup file was saved to your device automatically.
          </p>
          <p className="text-[11px] mt-2" style={{ color: 'rgba(255,255,255,0.4)' }}>
            Local rev {conflict.localRevision} · Cloud rev {conflict.cloudRevision}
          </p>
        </div>

        <div className="flex flex-col gap-2">
          <button
            onClick={keepLocal}
            className="w-full py-3 rounded-xl font-semibold text-sm"
            style={{ background: 'linear-gradient(135deg, #7c3aed, #4f46e5)', color: '#fff' }}
          >
            Keep this device's version
          </button>
          <button
            onClick={useCloud}
            className="w-full py-2.5 rounded-xl font-medium text-sm"
            style={{ background: 'rgba(255,255,255,0.08)', color: '#fff' }}
          >
            Use the cloud version instead
          </button>
          <button
            onClick={dismiss}
            className="w-full py-1.5 text-xs"
            style={{ color: 'rgba(255,255,255,0.45)' }}
          >
            Decide later
          </button>
        </div>
      </div>
    </div>
  );
}
