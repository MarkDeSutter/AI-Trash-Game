(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const screens = ["route-screen", "simulation-screen", "pacman-screen", "end-screen"];

  let state = null;
  let map = null;
  let mapLayers = [];
  let busy = false;

  let pac = null;
  let pacResults = null;
  let pacSending = false;
  let simulationBusy = false;

  // ============================================================
  // MAP SETTINGS
  // ============================================================

  // Larger padding = more space around campus buildings.
  // Smaller padding = buildings closer to map edges.
  const MAP_PADDING_PIXELS = 30;

  // Positive = zoom closer.
  // Negative = zoom farther out.
  // Zero = automatically fit all buildings.
  const MAP_ZOOM_ADJUSTMENT = 0;

  // ============================================================
  // PACMAN MOVEMENT SETTINGS
  // ============================================================

  const DELTA = {
    UP: [1, 0],
    DOWN: [-1, 0],
    LEFT: [0, -1],
    RIGHT: [0, 1],
  };

  const KEYS = {
    ArrowUp: "UP",
    ArrowDown: "DOWN",
    ArrowLeft: "LEFT",
    ArrowRight: "RIGHT",
    w: "UP",
    a: "LEFT",
    s: "DOWN",
    d: "RIGHT",
  };

  // ============================================================
  // GENERAL UI FUNCTIONS
  // ============================================================

  function notice(text) {
    $("notice").textContent = text || "";
  }

  function screen(name) {
    screens.forEach((id) => {
      $(id).hidden = id !== name;
    });
  }

  async function api(path, data) {
    const opts =
      data === undefined
        ? {}
        : {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
            },
            body: JSON.stringify(data),
          };

    const rsp = await fetch(path, opts);

    if (!rsp.ok) {
      throw new Error(
        `Request ${path} failed (${rsp.status}): ${await rsp.text()}`,
      );
    }

    return rsp.json();
  }

  // ============================================================
  // LEAFLET MAP VIEW
  // ============================================================

  // This is the ONLY function that controls map zoom.
  function updateMapView(s) {
    if (!map || !s) return;

    const coords = Object.values(s.buildings).map((b) => [b.lat, b.lng]);

    if (!coords.length) return;

    // Geographic boundaries of all campus buildings.
    const bounds = L.latLngBounds(coords);

    // Refresh Leaflet's understanding of the map dimensions.
    map.invalidateSize({
      pan: false,
    });

    // Automatically fit all buildings inside the map.
    map.fitBounds(bounds, {
      animate: false,
      padding: [MAP_PADDING_PIXELS, MAP_PADDING_PIXELS],
    });

    // Apply additional manual zoom.
    if (MAP_ZOOM_ADJUSTMENT !== 0) {
      map.setZoom(map.getZoom() + MAP_ZOOM_ADJUSTMENT, {
        animate: false,
      });
    }
  }

  // ============================================================
  // INITIALIZE LEAFLET
  // ============================================================

  function initMap() {
    if (map) return;

    if (typeof L === "undefined") {
      throw new Error(
        "Map library could not load. Check your internet connection.",
      );
    }

    map = L.map("map", {
      dragging: false,
      scrollWheelZoom: false,
      doubleClickZoom: false,
      touchZoom: false,
      boxZoom: false,
      keyboard: false,
      zoomControl: false,

      // Allows small zoom increments like 0.1 or 0.2.
      zoomSnap: 0.1,

      attributionControl: true,
    });

    // OpenStreetMap background.
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      maxZoom: 19,
    }).addTo(map);

    // Update the map's dimensions if the browser resizes.
    window.addEventListener("resize", () => {
      if (map && state && !$("route-screen").hidden) {
        updateMapView(state);
      }
    });
  }

  // ============================================================
  // DRAW GRAPH
  // ============================================================

  function drawMap(s) {
    initMap();

    // Remove previously drawn graph elements.
    mapLayers.forEach((layer) => {
      map.removeLayer(layer);
    });

    mapLayers = [];

    const add = (layer) => {
      layer.addTo(map);
      mapLayers.push(layer);
      return layer;
    };

    const coords = (name) => [s.buildings[name].lat, s.buildings[name].lng];

    // ==========================================================
    // DRAW ACTIVE EDGES
    // ==========================================================

    for (const e of s.edges) {
      add(
        L.polyline([coords(e.source), coords(e.target)], {
          color: "#455b4f",
          weight: 4,
          opacity: 0.85,
          interactive: false,
        }),
      );

      // Calculate midpoint for the edge cost label.
      const mid = [
        (s.buildings[e.source].lat + s.buildings[e.target].lat) / 2,

        (s.buildings[e.source].lng + s.buildings[e.target].lng) / 2,
      ];

      // Display edge travel cost.
      add(
        L.marker(mid, {
          interactive: false,

          icon: L.divIcon({
            className: "edge-text",
            html: String(e.cost),
            iconSize: [22, 16],
            iconAnchor: [11, 8],
          }),
        }),
      );
    }

    // ==========================================================
    // DRAW REMOVED EDGES
    // ==========================================================

    // Attacked edges stay red but are not traversable.
    for (const [a, b] of s.removed) {
      add(
        L.polyline([coords(a), coords(b)], {
          color: "#c94254",
          weight: 5,
          opacity: 0.5,
          dashArray: "7 7",
          interactive: false,
        }),
      );

      const mid = [
        (s.buildings[a].lat + s.buildings[b].lat) / 2,

        (s.buildings[a].lng + s.buildings[b].lng) / 2,
      ];

      // Mark removed edges with an X.
      add(
        L.marker(mid, {
          interactive: false,

          icon: L.divIcon({
            className: "edge-text",
            html: "✕",
            iconSize: [20, 16],
            iconAnchor: [10, 8],
          }),
        }),
      );
    }

    // ==========================================================
    // DRAW BUILDING NODES
    // ==========================================================

    for (const [id, b] of Object.entries(s.buildings)) {
      const current = id === s.current;

      const canMove = s.available.includes(id);

      const visited = !s.unvisited.includes(id);

      // Building colors.
      const fill = current
        ? "#e8af40"
        : canMove
          ? "#48ba92"
          : visited
            ? "#adb6af"
            : "#5d84b4";

      const marker = add(
        L.circleMarker([b.lat, b.lng], {
          radius: current ? 18 : canMove ? 16 : 14,

          weight: canMove ? 4 : 2,

          color: canMove ? "#ffffff" : "#fff",

          fillColor: fill,

          fillOpacity: 1,

          interactive: canMove,

          bubblingMouseEvents: false,
        }),
      );

      // Display full building name.
      marker.bindTooltip(b.name, {
        permanent: true,
        direction: "top",
        offset: [0, -9],
        className: "node-label",
        interactive: false,
      });

      // Make valid neighboring buildings clickable.
      if (canMove) {
        marker.on("click", () => {
          chooseBuilding(id);
        });

        marker.getElement()?.setAttribute("role", "button");
      }
    }
  }

  // ============================================================
  // RENDER GAME STATE
  // ============================================================

  function render(s) {
    state = s;

    // Update score.
    $("score").textContent = s.total_score;

    // Update current building.
    $("location").textContent = s.current_name;

    // Update campus progress.
    $("progress-label").textContent = `${s.visited} / ${s.required} visited`;

    $("percentage").textContent = `${
      s.required ? Math.round((100 * s.visited) / s.required) : 100
    }%`;

    $("progress-fill").style.width =
      (s.required ? (100 * s.visited) / s.required : 100) + "%";

    $("remaining").textContent = `${s.remaining} building${
      s.remaining === 1 ? "" : "s"
    } remaining`;

    // ==========================================================
    // DISPLAY ATTACK INFORMATION
    // ==========================================================

    const attack = $("attack-alert");

    attack.hidden = !s.last_attack;

    if (s.last_attack) {
      attack.textContent = `⚠ Route blocked: ${
        s.buildings[s.last_attack[0]].name
      } ↔ ${s.buildings[s.last_attack[1]].name}`;
    }

    // ==========================================================
    // DETERMINE ACTIVE SCREEN
    // ==========================================================

    if (s.pending_pacman) {
      screen("pacman-screen");

      startPacman();
    } else if (s.finished) {
      screen("end-screen");

      $("end-heading").textContent = s.won
        ? "All buildings visited!"
        : "Route ended";

      $("end-score").textContent = s.total_score;

      $("end-message").textContent = s.won
        ? "You completed the campus challenge. Lower scores mean a more efficient trip."
        : `Could not reach all buildings before the route ended. ${s.remaining} remaining.`;
    } else {
      screen("route-screen");

      drawMap(s);

      // Recalculate the map when returning from Pacman
      // or when displaying the route screen.
      setTimeout(() => {
        if (!$("route-screen").hidden && state === s) {
          updateMapView(s);
        }
      }, 30);
    }
  }

  // ============================================================
  // BUILDING SELECTION
  // ============================================================

  async function chooseBuilding(id) {
    if (busy || !state?.available.includes(id)) {
      return;
    }

    busy = true;

    notice("");

    try {
      render(
        await api("/api/move", {
          building: id,
        }),
      );
    } catch (e) {
      notice(e.message);
    } finally {
      busy = false;
    }
  }

  // ============================================================
  // START PACMAN
  // ============================================================

  async function startPacman() {
    pacResults = null;

    pacSending = false;

    $("pac-results").hidden = true;

    try {
      const p = await api("/api/pacman");

      pac = {
        ...p,
        trash: new Set(p.trash),
        moves: 0,
      };

      renderPacman();
    } catch (e) {
      notice(e.message);
    }
  }

  // ============================================================
  // PACMAN MOVEMENT
  // ============================================================

  function legal(pos, dir) {
    const r = Math.floor(pos / pac.grid);

    const c = pos % pac.grid;

    const [dr, dc] = DELTA[dir];

    return r + dr >= 0 && r + dr < pac.grid && c + dc >= 0 && c + dc < pac.grid;
  }

  function won() {
    return pac.pos === pac.grid * pac.grid - 1 && pac.trash.size === 0;
  }

  function movePacman(dir) {
    if (!pac || pacSending || pacResults || !legal(pac.pos, dir) || won()) {
      return;
    }

    const r = Math.floor(pac.pos / pac.grid) + DELTA[dir][0];

    const c = (pac.pos % pac.grid) + DELTA[dir][1];

    pac.pos = r * pac.grid + c;

    pac.trash.delete(pac.pos);

    pac.moves++;

    renderPacman();

    if (won()) {
      finishPacman();
    }
  }

  // ============================================================
  // RENDER PACMAN BOARD
  // ============================================================

  function renderPacman() {
    if (!pac) return;

    const grid = $("pac-grid");

    grid.style.gridTemplateColumns = `repeat(${pac.grid},1fr)`;

    grid.replaceChildren();

    for (let r = pac.grid - 1; r >= 0; r--) {
      for (let c = 0; c < pac.grid; c++) {
        const id = r * pac.grid + c;

        const cell = document.createElement("div");

        cell.className =
          "pac-cell" + (id === pac.grid * pac.grid - 1 ? " exit" : "");

        cell.textContent =
          id === pac.pos
            ? "🟡"
            : pac.trash.has(id)
              ? "🗑️"
              : id === pac.grid * pac.grid - 1
                ? "🚪"
                : "";

        grid.appendChild(cell);
      }
    }

    $("pac-status").textContent =
      `Moves: ${pac.moves}   •   Trash left: ${pac.trash.size}`;

    document.querySelectorAll("#pad button").forEach((b) => {
      b.disabled = won() || !legal(pac.pos, b.dataset.dir);
    });
  }

  // ============================================================
  // FINISH PACMAN
  // ============================================================

  async function finishPacman() {
    if (!pac || pacSending) return;

    pacSending = true;

    $("pac-status").textContent = "Challenge complete! Saving result...";

    try {
      pacResults = await api("/api/pacman/finish", {
        moves: pac.moves,
        turn: pac.turn,
      });

      $("pac-status").textContent = "All trash collected!";

      $("pac-summary").textContent =
        `Your moves: ${pacResults.moves} · ` +
        `Optimal: ${pacResults.optimal_cost} · ` +
        `Penalty: +${pacResults.penalty}`;

      $("pac-results").hidden = false;
    } catch (e) {
      pacSending = false;

      notice(e.message);
    }
  }

  // ============================================================
  // CONTINUE ROUTE AFTER PACMAN
  // ============================================================

  $("continue").addEventListener("click", () => {
    if (pacResults) {
      pac = null;

      render(pacResults.state);
    }
  });

  // ============================================================
  // PACMAN BUTTON CONTROLS
  // ============================================================

  document.querySelectorAll("#pad button").forEach((b) => {
    b.addEventListener("click", () => {
      movePacman(b.dataset.dir);
    });
  });

  // ============================================================
  // PACMAN KEYBOARD CONTROLS
  // ============================================================

  document.addEventListener("keydown", (e) => {
    if (
      $("pacman-screen").hidden ||
      !pac ||
      e.target instanceof HTMLInputElement
    ) {
      return;
    }

    const dir = KEYS[e.key] || KEYS[e.key.toLowerCase()];

    if (dir) {
      e.preventDefault();

      movePacman(dir);
    }
  });

  // ============================================================
  // START NEW ROUTE GAME
  // ============================================================

  async function newGame() {
    if (
      !confirm(
        "Start a brand new route with new edges and costs? Your current progress will be lost.",
      )
    ) {
      return;
    }

    busy = true;

    notice("");

    pac = null;

    try {
      render(await api("/api/new", {}));
    } catch (e) {
      notice(e.message);
    } finally {
      busy = false;
    }
  }

  // ============================================================
  // BUTTON EVENT LISTENERS
  // ============================================================

  $("restart").addEventListener("click", newGame);

  $("play-again").addEventListener("click", newGame);

  function displaySimulationResults(job) {
    const body = $("simulation-summary");
    body.replaceChildren();

    for (const [strategy, summary] of Object.entries(job.summaries)) {
      const scores = summary.successful_total_score;
      const cells = [
        strategy === "random" ? "Random legal move" : "Expectimax",
        String(summary.runs),
        `${(summary.success_rate * 100).toFixed(1)}% (${Math.round(
          summary.success_rate * summary.runs,
        )})`,
        scores.average === null ? "N/A" : scores.average.toFixed(2),
        scores.best === null ? "N/A" : scores.best.toFixed(2),
        scores.worst === null ? "N/A" : scores.worst.toFixed(2),
        scores.stdev === null ? "N/A" : scores.stdev.toFixed(2),
      ];
      const row = document.createElement("tr");
      cells.forEach((value) => {
        const cell = document.createElement("td");
        cell.textContent = value;
        row.append(cell);
      });
      body.append(row);
    }

    $("simulation-seed-list").textContent = job.seeds
      .map(
        (seed) =>
          `Trial ${seed.trial}: scenario=${seed.scenario_seed}, ` +
          `route/attack=${seed.route_seed}, board=${seed.board_seed}, ` +
          `policy=${seed.policy_seed}`,
      )
      .join("\n");
    $("simulation-download").href = job.results_url;
    $("simulation-results").hidden = false;
  }

  async function startSimulation() {
    if (simulationBusy) return;
    simulationBusy = true;
    $("run-simulation").disabled = true;
    $("back-to-game").disabled = true;
    $("simulation-results").hidden = true;
    $("simulation-status").textContent =
      "Running the preset matched scenarios. Game actions are paused until it finishes.";

    try {
      const results = await api("/api/simulation/run", {});
      $("simulation-status").textContent =
        `Complete: ${results.total} trials per strategy. Master seed: ${results.seed}.`;
      displaySimulationResults(results);
    } catch (error) {
      $("simulation-status").textContent = error.message;
    } finally {
      simulationBusy = false;
      $("run-simulation").disabled = false;
      $("back-to-game").disabled = false;
    }
  }

  $("open-simulation").addEventListener("click", () => {
    notice("");
    screen("simulation-screen");
  });

  $("back-to-game").addEventListener("click", () => {
    screen("route-screen");
    if (state) {
      drawMap(state);
      setTimeout(() => updateMapView(state), 30);
    }
  });

  $("run-simulation").addEventListener("click", startSimulation);

  // ============================================================
  // INITIAL GAME LOAD
  // ============================================================

  api("/api/state")
    .then(render)
    .catch((e) => {
      notice(e.message);
    });
})();
