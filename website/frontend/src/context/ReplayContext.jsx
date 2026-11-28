// context/ReplayContext.jsx
import React, { createContext, useContext, useState, useEffect, useRef, useMemo } from 'react';
import { getRuns, getTimeline } from '../api/client';

const ReplayContext = createContext(null);

export function ReplayProvider({ children }) {
  const [runs, setRuns] = useState([]);
  const [selectedRunId, setSelectedRunId] = useState(null);
  const [strategy, setStrategy] = useState('selective'); // none | inorder | selective
  const [timeline, setTimeline] = useState(null);
  const [timelineLoading, setTimelineLoading] = useState(false);

  const totalTicks = timeline?.ticks || 120;
  const tickSeconds = timeline?.tickSeconds || 5;

  const [currentTick, setCurrentTick] = useState(60); // default to mid-trip (~50%)
  const [isPlaying, setIsPlaying] = useState(false);
  const [speed, setSpeed] = useState(1); // 1x, 2x, 4x

  const timerRef = useRef(null);
  const initialTickSetForRunRef = useRef(null);

  // 1. Initial load of historical runs
  useEffect(() => {
    let cancelled = false;
    getRuns(20)
      .then((list) => {
        if (!cancelled && list && list.length > 0) {
          setRuns(list);
          setSelectedRunId((prev) => prev || list[0].id);
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  // 2. Fetch timeline whenever selectedRunId or strategy changes
  useEffect(() => {
    if (!selectedRunId) return;

    let cancelled = false;
    setTimelineLoading(true);
    getTimeline(selectedRunId, strategy)
      .then((tl) => {
        if (!cancelled && tl) {
          setTimeline(tl);
          // When loading a run for the first time, set initial tick to mid-trip if not already playing
          if (initialTickSetForRunRef.current !== selectedRunId && !isPlaying) {
            initialTickSetForRunRef.current = selectedRunId;
            setCurrentTick(Math.floor((tl.ticks || 120) / 2));
          }
        }
      })
      .catch(() => {})
      .finally(() => {
        if (!cancelled) setTimelineLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [selectedRunId, strategy]);

  // 3. Persistent background playback timer that stays alive across route changes
  useEffect(() => {
    if (isPlaying) {
      const intervalMs = Math.max(50, Math.round(1000 / speed));

      timerRef.current = setInterval(() => {
        setCurrentTick((prev) => {
          if (prev >= totalTicks - 1) {
            setIsPlaying(false);
            return prev;
          }
          return prev + 1;
        });
      }, intervalMs);
    } else {
      if (timerRef.current) clearInterval(timerRef.current);
    }

    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [isPlaying, speed, totalTicks]);

  const play = () => {
    if (currentTick >= totalTicks - 1) {
      setCurrentTick(0);
    }
    setIsPlaying(true);
  };

  const pause = () => setIsPlaying(false);

  const toggle = () => {
    if (isPlaying) pause();
    else play();
  };

  const seek = (tick) => {
    const clamped = Math.max(0, Math.min(totalTicks - 1, tick));
    setCurrentTick(clamped);
  };

  const reset = () => {
    pause();
    setCurrentTick(0);
  };

  const selectRun = (runId) => {
    const numId = Number(runId);
    if (numId !== selectedRunId) {
      setSelectedRunId(numId);
    }
  };

  const value = useMemo(
    () => ({
      runs,
      setRuns,
      selectedRunId,
      setSelectedRunId: selectRun,
      strategy,
      setStrategy,
      timeline,
      timelineLoading,
      totalTicks,
      tickSeconds,
      currentTick,
      setCurrentTick,
      isPlaying,
      speed,
      setSpeed,
      play,
      pause,
      toggle,
      seek,
      reset,
    }),
    [
      runs,
      selectedRunId,
      strategy,
      timeline,
      timelineLoading,
      totalTicks,
      tickSeconds,
      currentTick,
      isPlaying,
      speed,
    ]
  );

  return <ReplayContext.Provider value={value}>{children}</ReplayContext.Provider>;
}

export function useReplayContext() {
  const ctx = useContext(ReplayContext);
  if (!ctx) {
    throw new Error('useReplayContext must be used within a ReplayProvider');
  }
  return ctx;
}
