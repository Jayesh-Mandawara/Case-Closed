window.CaseClosedWS = (function () {
  const MAX_RETRY_DELAY = 30000;

  function connectRoom(roomCode, onEvent, onStatus) {
    let socket = null;
    let pingInterval = null;
    let retryTimeout = null;
    let retryDelay = 1000;
    let stopped = false;

    function updateStatus(state, delay) {
      const element = document.getElementById("roomConnectionStatus");
      const labels = {
        connecting: "Connecting live updates…",
        connected: "Live updates connected",
        reconnecting: `Live updates reconnecting${delay ? ` · retry in ${Math.ceil(delay / 1000)}s` : ""}`,
        rejected: "Live connection rejected · refresh or sign in again",
        unavailable: "Live updates unavailable · automatic refresh remains active",
        closed: "Live connection closed",
      };

      if (element) {
        element.dataset.state = state;
        element.textContent = labels[state] || labels.unavailable;
      }

      if (typeof onStatus === "function") {
        try {
          onStatus(state, delay);
        } catch (error) {
          console.error("CASE CLOSED WebSocket status callback failed.", error);
        }
      }
    }

    function clearPing() {
      if (pingInterval !== null) {
        window.clearInterval(pingInterval);
        pingInterval = null;
      }
    }

    function scheduleReconnect() {
      if (stopped || retryTimeout !== null) return;

      const delay = retryDelay;
      retryDelay = Math.min(retryDelay * 2, MAX_RETRY_DELAY);
      updateStatus("reconnecting", delay);
      retryTimeout = window.setTimeout(function () {
        retryTimeout = null;
        open();
      }, delay);
    }

    function open() {
      if (stopped) return;
      updateStatus("connecting");

      const protocol = window.location.protocol === "https:" ? "wss" : "ws";
      const url = `${protocol}://${window.location.host}/ws/game/${encodeURIComponent(roomCode)}/`;

      try {
        socket = new WebSocket(url);
      } catch (error) {
        console.error("CASE CLOSED could not open the room WebSocket.", error);
        scheduleReconnect();
        return;
      }

      socket.onopen = function () {
        if (stopped) {
          socket.close(1000, "Connection no longer needed");
          return;
        }
        retryDelay = 1000;
        updateStatus("connected");
        clearPing();
        pingInterval = window.setInterval(function () {
          if (!socket || socket.readyState !== WebSocket.OPEN) return;
          try {
            socket.send(JSON.stringify({ type: "ping" }));
          } catch (error) {
            console.warn("CASE CLOSED room heartbeat failed.", error);
            socket.close();
          }
        }, 25000);
      };

      socket.onmessage = function (event) {
        let data;
        try {
          data = JSON.parse(event.data);
        } catch (error) {
          console.warn("CASE CLOSED received an invalid room event.", error);
          return;
        }

        if (!data || typeof data !== "object" || Array.isArray(data) || data.type === "pong") return;
        if (typeof onEvent !== "function") return;

        try {
          onEvent(data);
        } catch (error) {
          console.error("CASE CLOSED room event handler failed.", error);
        }
      };

      socket.onerror = function () {
        updateStatus("reconnecting", retryDelay);
      };

      socket.onclose = function (event) {
        clearPing();
        socket = null;
        if (stopped) return;

        if (event.code === 4003 || event.code === 1008) {
          stopped = true;
          updateStatus("rejected");
          return;
        }

        scheduleReconnect();
      };
    }

    const controller = {
      close() {
        if (stopped) return;
        stopped = true;
        clearPing();
        if (retryTimeout !== null) {
          window.clearTimeout(retryTimeout);
          retryTimeout = null;
        }
        if (socket && socket.readyState < WebSocket.CLOSING) {
          socket.close(1000, "Page closed");
        }
        updateStatus("closed");
      },
    };

    if (!roomCode || typeof WebSocket === "undefined") {
      updateStatus("unavailable");
      return controller;
    }

    window.addEventListener("pagehide", controller.close, { once: true });
    open();
    return controller;
  }

  return { connectRoom };
})();
