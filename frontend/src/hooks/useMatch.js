
import { useEffect, useRef, useState } from "react";
import { api, getWebSocketUrl } from "../services/api";

const MAX_BALLS = 50;
const MAX_CHAT_EVENTS = 100;

export function useMatch(matchId = "demo") {
  const [match, setMatch] = useState(null);
  const [balls, setBalls] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [connection, setConnection] = useState("connecting");
  const [leaderboardVersion, setLeaderboardVersion] = useState(0);
  const [chatEvents, setChatEvents] = useState([]);
  const [reconnectVersion, setReconnectVersion] = useState(0);
  const [retryVersion, setRetryVersion] = useState(0);

  const lastSeqRef = useRef(0);
  const matchRef = useRef(null);

  useEffect(() => {
    let active = true;
    let socket = null;
    let reconnectTimer = null;
    let reconnectAttempts = 0;
    let connectedBefore = false;

    const controller = new AbortController();

    function updateMatch(nextMatch) {
      matchRef.current = nextMatch;
      setMatch(nextMatch);
    }

    async function refreshMatch() {
      try {
        const data = await api.getMatches(controller.signal);

        if (!active) return;

        const current = data.matches.find(
          (item) => item.id === matchId
        );

        if (!current) {
          throw new Error("Match not found");
        }

        if (
          !matchRef.current ||
          current.last_seq >= matchRef.current.last_seq
        ) {
          updateMatch(current);
        }

        setError(null);
      } catch (err) {
        if (active && err.name !== "AbortError") {
          setError(err.message);
        }
      }
    }

    function handleBall(ball) {
      if (ball.seq <= lastSeqRef.current) return;

      if (ball.seq !== lastSeqRef.current + 1) {
        socket?.close();
        return;
      }

      lastSeqRef.current = ball.seq;

      setBalls((previous) =>
        [...previous, ball].slice(-MAX_BALLS)
      );

      const current = matchRef.current;

      if (!current || ball.seq <= current.last_seq) {
        return;
      }

      const sameInnings =
        current.cycle_id === ball.cycle_id &&
        current.innings === ball.innings;

      if (!sameInnings) {
        refreshMatch();
        return;
      }

      const remainingBalls = Math.max(
        0,
        current.total_overs * 6 - ball.legal_balls
      );

      const runsNeeded = Math.max(
        0,
        (current.target ?? 0) - ball.total_runs
      );

      const requiredRunRate =
        ball.innings === 2 && remainingBalls > 0
          ? Math.round(
              (runsNeeded * 6 * 100) / remainingBalls
            ) / 100
          : null;

      updateMatch({
        ...current,
        batting_team: ball.batting_team,
        runs: ball.total_runs,
        wickets: ball.total_wickets,
        legal_balls: ball.legal_balls,
        overs: ball.overs,
        run_rate: ball.run_rate,
        required_run_rate: requiredRunRate,
        last_seq: ball.seq,
        updated_at: ball.created_at,
      });

      const inningsEnded =
        ball.total_wickets >= 10 ||
        ball.legal_balls >= current.total_overs * 6;

      const chaseCompleted =
        ball.innings === 2 &&
        current.target !== null &&
        ball.total_runs >= current.target;

      if (inningsEnded || chaseCompleted) {
        refreshMatch();
      }
    }

    function connect() {
      if (!active) return;

      setConnection(
        connectedBefore ? "reconnecting" : "connecting"
      );

      socket = new WebSocket(
        getWebSocketUrl(matchId, lastSeqRef.current)
      );

      socket.onopen = () => {
        if (!active) return;

        setConnection("connected");
        reconnectAttempts = 0;

        if (connectedBefore) {
          setReconnectVersion((value) => value + 1);
          setLeaderboardVersion((value) => value + 1);
          refreshMatch();
        }

        connectedBefore = true;
      };

      socket.onmessage = (event) => {
        if (!active) return;

        try {
          const message = JSON.parse(event.data);

          switch (message.type) {
            case "ball":
              handleBall(message);
              break;

            case "leaderboard":
              setLeaderboardVersion((value) => value + 1);
              break;

            case "chat":
              setChatEvents((previous) => {
                if (
                  previous.some(
                    (item) => item.id === message.id
                  )
                ) {
                  return previous;
                }

                return [...previous, message].slice(
                  -MAX_CHAT_EVENTS
                );
              });
              break;

            default:
              break;
          }
        } catch (err) {
          console.error("Invalid WebSocket event:", err);
          socket?.close();
        }
      };

      socket.onerror = () => {
        if (active) {
          setConnection("reconnecting");
        }
      };

      socket.onclose = () => {
        if (!active) return;

        setConnection("reconnecting");

        const delay = Math.min(
          1000 * 2 ** reconnectAttempts,
          10000
        );

        reconnectAttempts += 1;

        reconnectTimer = setTimeout(connect, delay);
      };
    }

    async function initialize() {
      setLoading(true);
      setError(null);
      setMatch(null);
      setBalls([]);
      setChatEvents([]);
      setConnection("connecting");

      matchRef.current = null;
      lastSeqRef.current = 0;

      try {
        const data = await api.getMatches(controller.signal);

        if (!active) return;

        const current = data.matches.find(
          (item) => item.id === matchId
        );

        if (!current) {
          throw new Error("Match not found");
        }

        updateMatch(current);

        const history = await api.getBalls(
          matchId,
          Math.max(0, current.last_seq - MAX_BALLS),
          controller.signal
        );

        if (!active) return;

        const initialBalls = history.balls
          .filter((ball) => ball.seq <= current.last_seq)
          .slice(-MAX_BALLS);

        setBalls(initialBalls);
        lastSeqRef.current = current.last_seq;

        connect();
      } catch (err) {
        if (active && err.name !== "AbortError") {
          setError(err.message);
          setConnection("disconnected");
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    initialize();

    return () => {
      active = false;

      controller.abort();
      clearTimeout(reconnectTimer);

      if (socket) {
        socket.onopen = null;
        socket.onmessage = null;
        socket.onerror = null;
        socket.onclose = null;
        socket.close();
      }
    };
  }, [matchId, retryVersion]);

  function retry() {
    setRetryVersion((value) => value + 1);
  }

  return {
    match,
    balls,
    loading,
    error,
    connection,
    leaderboardVersion,
    chatEvents,
    reconnectVersion,
    retry,
  };
}
