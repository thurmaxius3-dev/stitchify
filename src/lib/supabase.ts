/**
 * supabase.ts — Cloud sync layer for Stitchify.
 *
 * Handles auth (email/password + OAuth) and project CRUD against Supabase.
 * All functions are no-ops when the user is not signed in.
 */

import { createClient, type SupabaseClient, type User } from '@supabase/supabase-js';
import type { SavedProject } from './db';

const SUPABASE_URL = import.meta.env.VITE_SUPABASE_URL as string | undefined;
const SUPABASE_ANON_KEY = import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined;

export let supabase: SupabaseClient | null = null;

try {
  if (
    SUPABASE_URL &&
    SUPABASE_ANON_KEY &&
    SUPABASE_URL.startsWith('http')
  ) {
    supabase = createClient(SUPABASE_URL, SUPABASE_ANON_KEY);
  }
} catch (e) {
  console.warn('Supabase init skipped (missing or invalid env vars):', e);
  supabase = null;
}

// ─── Auth ────────────────────────────────────────────────────────────────────

export async function getUser(): Promise<User | null> {
  if (!supabase) return null;
  const { data } = await supabase.auth.getUser();
  return data.user ?? null;
}

export async function signUp(email: string, password: string) {
  if (!supabase) throw new Error('Supabase not configured');
  return supabase.auth.signUp({
    email,
    password,
    options: {
      emailRedirectTo: window.location.origin,  // always redirects to whichever domain is live
    },
  });
}

export async function signIn(email: string, password: string) {
  if (!supabase) throw new Error('Supabase not configured');
  return supabase.auth.signInWithPassword({ email, password });
}

export async function signInWithGoogle() {
  if (!supabase) throw new Error('Supabase not configured');
  return supabase.auth.signInWithOAuth({
    provider: 'google',
    options: { redirectTo: window.location.origin },
  });
}

export async function signOut() {
  if (!supabase) return;
  await supabase.auth.signOut();
}

export function onAuthStateChange(callback: (user: User | null) => void) {
  if (!supabase) return () => {};
  const { data } = supabase.auth.onAuthStateChange((_event, session) => {
    callback(session?.user ?? null);
  });
  return () => data.subscription.unsubscribe();
}

// ─── Cloud project CRUD ───────────────────────────────────────────────────────

export interface CloudProject {
  id: string;
  user_id: string;
  name: string;
  width: number;
  height: number;
  color_system: string;
  color_count: number;
  progress: number;
  stitched: number;
  total: number;
  matrix: number[];
  done_matrix: number[];
  active_dmc_indices: number[] | null;
  origin_x: number;
  origin_y: number;
  updated_at: string;
  revision: number;
}

function toCloud(p: SavedProject, userId: string): CloudProject {
  return {
    id: p.id,
    user_id: userId,
    name: p.name,
    width: p.width,
    height: p.height,
    color_system: p.colorSystem,
    color_count: p.colorCount,
    progress: p.progress,
    stitched: p.stitched,
    total: p.total,
    matrix: p.matrix,
    done_matrix: p.doneMatrix,
    active_dmc_indices: p.activeDmcIndices,
    origin_x: p.originX,
    origin_y: p.originY,
    updated_at: new Date(p.updatedAt).toISOString(),
    revision: p.revision ?? 0,
  };
}

export function fromCloud(c: CloudProject): SavedProject {
  return {
    id: c.id,
    name: c.name,
    width: c.width,
    height: c.height,
    colorSystem: c.color_system,
    colorCount: c.color_count,
    progress: c.progress,
    stitched: c.stitched,
    total: c.total,
    matrix: c.matrix,
    doneMatrix: c.done_matrix,
    activeDmcIndices: c.active_dmc_indices,
    originX: c.origin_x,
    originY: c.origin_y,
    updatedAt: new Date(c.updated_at).getTime(),
    syncedAt: Date.now(),
    // A pulled copy is, by definition, in sync with the cloud at this revision.
    revision: c.revision ?? 0,
    syncedRevision: c.revision ?? 0,
  };
}

export type PushResult =
  | { status: 'pushed' }
  | { status: 'conflict'; cloudRevision: number }
  | { status: 'error' }
  | { status: 'skipped' };

/**
 * Push a project to the cloud using optimistic concurrency on `revision`.
 *
 * Guarantee: a write only lands if it strictly advances the cloud copy's
 * revision. A stale device (lower revision) can therefore never blindly
 * clobber newer cloud data — the previous behaviour that caused progress loss.
 *
 * - No cloud row yet        → insert.
 * - local.revision > cloud  → conditional update guarded by `.lt(revision)`
 *                             (guards against a racing writer between the read
 *                             and the write; 0 rows updated ⇒ conflict).
 * - local.revision <= cloud → conflict (cloud is same-or-newer; do not push).
 */
export async function pushProjectToCloud(
  project: SavedProject,
  userId: string
): Promise<PushResult> {
  if (!supabase) return { status: 'skipped' };

  const localRevision = project.revision ?? 0;

  const { data: existing, error: fetchErr } = await supabase
    .from('projects')
    .select('revision')
    .eq('id', project.id)
    .maybeSingle();

  if (fetchErr) {
    console.error('[Stitchify] Cloud push pre-check failed:', fetchErr.message);
    return { status: 'error' };
  }

  // No cloud row yet — insert it.
  if (!existing) {
    const { error } = await supabase.from('projects').insert(toCloud(project, userId));
    if (error) {
      // A concurrent insert may have created the row first — treat as conflict.
      console.error('[Stitchify] Cloud insert failed:', error.message);
      return { status: 'conflict', cloudRevision: 0 };
    }
    return { status: 'pushed' };
  }

  const cloudRevision = (existing as { revision: number }).revision ?? 0;

  // Cloud is same-or-newer than us → pushing would discard newer cloud work.
  if (cloudRevision >= localRevision) {
    return { status: 'conflict', cloudRevision };
  }

  // We are strictly ahead — update, but only if the cloud revision is still
  // below ours (defends against a writer that raced us since the read above).
  const { data: updated, error } = await supabase
    .from('projects')
    .update(toCloud(project, userId))
    .eq('id', project.id)
    .lt('revision', localRevision)
    .select('id');

  if (error) {
    console.error('[Stitchify] Cloud update failed:', error.message);
    return { status: 'error' };
  }
  if (!updated || updated.length === 0) {
    // Someone advanced the cloud revision between our read and write.
    return { status: 'conflict', cloudRevision };
  }
  return { status: 'pushed' };
}

export async function fetchCloudProjects(userId: string): Promise<SavedProject[]> {
  if (!supabase) return [];
  const { data, error } = await supabase
    .from('projects')
    .select('*')
    .eq('user_id', userId)
    .order('updated_at', { ascending: false });
  if (error) {
    console.error('[Stitchify] Cloud fetch failed:', error.message);
    return [];
  }
  return (data as CloudProject[]).map(fromCloud);
}

export async function deleteCloudProject(id: string): Promise<void> {
  if (!supabase) return;
  await supabase.from('projects').delete().eq('id', id);
}

// ─── Share links ─────────────────────────────────────────────────────────────────────

export async function createShareLink(project: {
  name: string;
  width: number;
  height: number;
  matrix: number[];
  activeDmcIndices: number[] | null;
}): Promise<string | null> {
  if (!supabase) return null;
  const { data, error } = await supabase
    .from('shared_patterns')
    .insert({
      name: project.name,
      width: project.width,
      height: project.height,
      matrix: project.matrix,
      active_dmc_indices: project.activeDmcIndices,
    })
    .select('id')
    .single();
  if (error) {
    console.error('[Stitchify] Share link creation failed:', error.message);
    return null;
  }
  return data.id as string;
}

export async function fetchSharedPattern(id: string) {
  if (!supabase) return null;
  const { data, error } = await supabase
    .from('shared_patterns')
    .select('*')
    .eq('id', id)
    .single();
  if (error) return null;
  return data;
}
