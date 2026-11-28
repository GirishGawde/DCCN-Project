// hooks/useReplay.js
import { useReplayContext } from '../context/ReplayContext';

/**
 * Hook providing access to the global background replay engine.
 * Maintains persistent playback state across route transitions.
 */
export function useReplay() {
  return useReplayContext();
}
