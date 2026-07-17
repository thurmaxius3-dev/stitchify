/**
 * autoSave.ts — Debounced auto-save orchestrator.
 *
 * Call `scheduleAutoSave(snapshot)` whenever the project changes.
 * It debounces writes to IndexedDB (local) and optionally syncs to Supabase.
 */

import { saveProject, loadProject, setLastOpenProjectId, type SavedProject } from './db';
import { pushProjectToCloud } from './supabase';

const DEBOUNCE_MS = 2000;

let _timer: ReturnType<typeof setTimeout> | null = null;
let _userId: string | null = null;
let _cloudEnabled = false;

/** Called by auth state changes in the store. */
export function setCloudUser(userId: string | null, enabled: boolean) {
  _userId = userId;
  _cloudEnabled = enabled;
}

export type SaveStatus = 'idle' | 'pending' | 'saving' | 'saved' | 'error';

type StatusListener = (s: SaveStatus) => void;
const _listeners = new Set<StatusListener>();

export function onSaveStatus(fn: StatusListener): () => void {
  _listeners.add(fn);
  return () => { _listeners.delete(fn); };
}

function emit(status: SaveStatus) {
  _listeners.forEach((fn) => fn(status));
}

/** Sync outcome events, consumed by the store to update revision bookkeeping
 *  and to surface conflicts to the user. */
export type SyncEvent =
  | { type: 'pushed'; projectId: string; revision: number }
  | { type: 'conflict'; projectId: string; localRevision: number; cloudRevision: number };

type SyncListener = (e: SyncEvent) => void;
const _syncListeners = new Set<SyncListener>();

export function onSyncEvent(fn: SyncListener): () => void {
  _syncListeners.add(fn);
  return () => { _syncListeners.delete(fn); };
}

function emitSync(e: SyncEvent) {
  _syncListeners.forEach((fn) => fn(e));
}

/**
 * Mark the IndexedDB copy as synced up to `revision`, without downgrading it.
 * A newer save may have landed while the push was in flight; only stamp
 * syncedRevision when the stored revision still matches what we pushed.
 */
async function markSynced(projectId: string, revision: number) {
  const current = await loadProject(projectId);
  if (current && current.revision === revision) {
    current.syncedRevision = revision;
    current.syncedAt = Date.now();
    await saveProject(current);
  }
}

export function scheduleAutoSave(project: SavedProject) {
  if (_timer) clearTimeout(_timer);
  emit('pending');
  _timer = setTimeout(() => {
    _timer = null;
    doSave(project);
  }, DEBOUNCE_MS);
}

async function doSave(project: SavedProject) {
  emit('saving');
  try {
    await saveProject(project);
    await setLastOpenProjectId(project.id);

    // Only push when there are unsynced edits (revision beyond last synced).
    // This avoids a spurious conflict when a page-hide flush re-saves a project
    // whose current revision already matches the cloud copy.
    if (_cloudEnabled && _userId && project.revision > project.syncedRevision) {
      const result = await pushProjectToCloud(project, _userId);
      if (result.status === 'pushed') {
        await markSynced(project.id, project.revision);
        emitSync({ type: 'pushed', projectId: project.id, revision: project.revision });
      } else if (result.status === 'conflict') {
        // The cloud already has a same-or-newer revision. We did NOT overwrite
        // it (local work is safe locally); surface the conflict so the pull
        // path can reconcile without silently discarding either side.
        emitSync({
          type: 'conflict',
          projectId: project.id,
          localRevision: project.revision,
          cloudRevision: result.cloudRevision,
        });
        emit('error');
        return;
      }
      // 'error' / 'skipped' — local save already succeeded; just fall through.
    }

    emit('saved');
    // Reset to idle after 2 s so the indicator fades
    setTimeout(() => emit('idle'), 2000);
  } catch (err) {
    console.error('[Stitchify] Auto-save failed:', err);
    emit('error');
  }
}

/** Force an immediate save (e.g. on page hide). */
export function flushAutoSave(project: SavedProject) {
  if (_timer) {
    clearTimeout(_timer);
    _timer = null;
  }
  return doSave(project);
}
