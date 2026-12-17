(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const STAGES = [
    "welcome",
    "pre_review",
    "briefing",
    "route",
    "building",
    "pacman",
    "results",
    "post_review",
    "simulation",
  ];
  // Map preferences. Positive ZOOM_ADJUSTMENT moves closer but may clip edge buildings.
  const MAP_PADDING_PIXELS = 30;
  const MAP_ZOOM_ADJUSTMENT = 0;
  const TILE_OPACITY = 0.35;
  const DELTA = { UP: [1, 0], DOWN: [-1, 0], LEFT: [0, -1], RIGHT: [0, 1] };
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
  let state = null,
    map = null,
    mapLayers = [],
    busy = false,
    pac = null,
    pacResults = null,
    pacSending = false,
    simulationBusy = false;
  let htmlQuizAnswers = { pre: {}, post: {} };

  function notice(text = "") {
    $("notice").textContent = text;
  }
  function show(phase) {
    STAGES.forEach((id) => ($(id).hidden = id !== phase));
  }
  function topOfPage() {
    window.scrollTo({ top: 0, behavior: "instant" });
  }
  async function api(path, data) {
    const opts =
      data === undefined
        ? {}
        : {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data),
          };
    const res = await fetch(path, opts);
    if (!res.ok) {
      const body = await res.text();
      let message = body;
      try {
        message = JSON.parse(body).error || body;
      } catch {}
      throw new Error(message || `Request failed (${res.status})`);
    }
    return res.json();
  }
  async function act(path, data) {
    if (busy) return;
    busy = true;
    notice();
    try {
      render(await api(path, data));
    } catch (error) {
      notice(error.message);
    } finally {
      busy = false;
    }
  }

  function quizNode(q, i, selected, correction) {
    const question = document.createElement("fieldset");
    question.className = "question";
    const legend = document.createElement("legend");
    const no = document.createElement("span");
    no.className = "num";
    no.textContent = `${i + 1}.`;
    legend.append(no, document.createTextNode(q.q));
    question.append(legend);
    for (const letter of ["a", "b", "c", "d"]) {
      const label = document.createElement("label");
      label.className = "option";
      const radio = document.createElement("input");
      radio.type = "radio";
      radio.name = `answer-${q.id}`;
      radio.value = letter;
      radio.checked = selected === letter;
      radio.disabled = Boolean(correction);
      if (correction) {
        label.classList.add("locked");
        if (letter === correction.correct) label.classList.add("correct");
        else if (letter === selected && letter !== correction.correct)
          label.classList.add("incorrect");
      }
      label.append(radio, document.createTextNode(q[letter]));
      question.append(label);
    }
    if (correction) {
      const result = document.createElement("p");
      result.className = "feedback";
      const strong = document.createElement("strong");
      strong.textContent =
        selected === correction.correct
          ? "Correct! "
          : "Correct answer: " + correction.correct.toUpperCase() + ". ";
      result.append(strong, document.createTextNode(correction.exp));
      question.append(result);
    }
    return question;
  }
  function drawQuiz(target, qs, responses, corrections, which) {
    const parent = $(target);
    parent.replaceChildren();
    const byId = new Map((corrections || []).map((a) => [a.id, a]));
    qs.forEach((q, i) =>
      parent.append(quizNode(q, i, responses?.[q.id], byId.get(q.id))),
    );
    if (which) {
      const btn = $("submit-" + which);
      function update() {
        const answerSet = getAnswers(target, qs);
        htmlQuizAnswers[which] = answerSet;
        btn.disabled = Object.keys(answerSet).length !== qs.length;
      }
      parent.addEventListener("change", update, { once: false });
      update();
    }
  }
  function getAnswers(container, qs) {
    const a = {};
    for (const q of qs) {
      const answer = $(container).querySelector(
        `input[name="answer-${q.id}"]:checked`,
      );
      if (answer) a[q.id] = answer.value;
    }
    return a;
  }

  function initMap(s) {
    if (map) return;
    if (typeof L === "undefined")
      throw new Error("Cannot load Leaflet. Check your internet connection.");
    map = L.map("map", {
      dragging: false,
      scrollWheelZoom: false,
      doubleClickZoom: false,
      touchZoom: false,
      boxZoom: false,
      keyboard: false,
      zoomControl: false,
      zoomSnap: 0.1,
      attributionControl: true,
    });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      opacity: TILE_OPACITY,
      maxZoom: 19,
    }).addTo(map);
    updateMapView(s);
    window.addEventListener("resize", () => {
      if (map && state && !$("route").hidden) updateMapView(state);
    });
  }
  // Single controlled place for map fit and zoom.
  function updateMapView(s) {
    if (!map || !s) return;
    const coords = Object.values(s.buildings).map((b) => [b.lat, b.lng]);
    if (!coords.length) return;
    const bounds = L.latLngBounds(coords);
    map.invalidateSize({ pan: false });
    map.fitBounds(bounds, {
      animate: false,
      padding: [MAP_PADDING_PIXELS, MAP_PADDING_PIXELS],
    });
    if (MAP_ZOOM_ADJUSTMENT !== 0)
      map.setZoom(map.getZoom() + MAP_ZOOM_ADJUSTMENT, { animate: false });
  }
  function drawMap(s) {
    initMap(s);
    mapLayers.forEach((layer) => map.removeLayer(layer));
    mapLayers = [];
    const add = (layer) => {
      layer.addTo(map);
      mapLayers.push(layer);
      return layer;
    };
    const coord = (id) => [s.buildings[id].lat, s.buildings[id].lng];
    for (const e of s.edges) {
      add(
        L.polyline([coord(e.source), coord(e.target)], {
          color: "#455b4f",
          weight: 4,
          opacity: 0.85,
          interactive: false,
        }),
      );
      const mid = [
        (s.buildings[e.source].lat + s.buildings[e.target].lat) / 2,
        (s.buildings[e.source].lng + s.buildings[e.target].lng) / 2,
      ];
      add(
        L.marker(mid, {
          interactive: false,
          icon: L.divIcon({
            className: "edge-text",
            html: String(e.cost),
            iconSize: [23, 16],
            iconAnchor: [11, 8],
          }),
        }),
      );
    }
    for (const [a, b] of s.removed) {
      add(
        L.polyline([coord(a), coord(b)], {
          color: "#c94254",
          weight: 5,
          opacity: 0.6,
          dashArray: "7 7",
          interactive: false,
        }),
      );
      const mid = [
        (s.buildings[a].lat + s.buildings[b].lat) / 2,
        (s.buildings[a].lng + s.buildings[b].lng) / 2,
      ];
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
    for (const [id, b] of Object.entries(s.buildings)) {
      const current = id === s.current,
        canMove = s.available.includes(id),
        visited = !s.unvisited.includes(id);
      const fill = current
        ? "#e8af40"
        : canMove
          ? "#48ba92"
          : visited
            ? "#adb6af"
            : "#5d84b4";
      const marker = add(
        L.circleMarker([b.lat, b.lng], {
          radius: current ? 16 : canMove ? 14 : 12,
          weight: canMove ? 5 : 3,
          color: "#fff",
          fillColor: fill,
          fillOpacity: 1,
          interactive: canMove,
          bubblingMouseEvents: false,
        }),
      );
      marker.bindTooltip(b.name, {
        permanent: true,
        direction: "top",
        offset: [0, -9],
        className: "node-label",
        interactive: false,
      });
      if (canMove) marker.on("click", () => chooseBuilding(id));
    }
  }
  async function chooseBuilding(id) {
    if (busy || state?.phase !== "route" || !state.available.includes(id))
      return;
    await act("/api/move", { building: id });
  }

  function render(s) {
    state = s;
    notice();
    show(s.phase);
    if (s.phase === "welcome") {
      drawQuiz("pre-quiz", s.quiz, htmlQuizAnswers.pre, null, "pre");
    } else if (s.phase === "pre_review") {
      $("pre-score").textContent =
        `You answered ${s.pre.score} of 10 correctly!`;
      drawQuiz("pre-feedback", s.quiz, s.pre.answers, s.pre.corrections);
    } else if (s.phase === "route") {
      $("score").textContent = s.total_score;
      $("location").textContent = s.current_name;
      $("progress-label").textContent = `${s.visited} / ${s.required} visited`;
      const rate = s.required ? (100 * s.visited) / s.required : 100;
      $("percentage").textContent = Math.round(rate) + "%";
      $("progress-fill").style.width = rate + "%";
      $("remaining").textContent =
        `${s.remaining} building${s.remaining === 1 ? "" : "s"} remaining`;
      $("attack-alert").hidden = !s.last_attack;
      if (s.last_attack) {
        $("attack-alert").textContent =
          `⚠ Route blocked: ${s.buildings[s.last_attack[0]].name} ↔ ${s.buildings[s.last_attack[1]].name}`;
      }
      drawMap(s);
      setTimeout(() => {
        if (state === s && !$("route").hidden) updateMapView(s);
      }, 40);
    } else if (s.phase === "building") {
      const lesson = s.lesson;
      $("lesson-name").textContent = lesson.name;
      $("lesson-heading").textContent = lesson.heading;
      $("lesson-icon").textContent = lesson.icon;
      $("lesson-text").textContent = lesson.text;
      $("lesson-type").textContent = lesson.role || "Campus sustainability";
      $("lesson-year").textContent = lesson.year
        ? `Milestone or opening year: ${lesson.year}`
        : "";
      $("leed-block").hidden = !lesson.leed;
      $("leed-level").textContent = lesson.feature;
    } else if (s.phase === "pacman") {
      startPacman(s.pacman);
    } else if (s.phase === "results") {
      $("end-heading").textContent = s.won
        ? "Awesome job! You completed the route."
        : "Great effort! Your shift has ended.";
      $("end-detail").textContent = s.won
        ? "You visited every sustainable campus stop!"
        : `You reached ${s.visited} of ${s.required} campus stops before the routes or turns ran out.`;
      $("end-score").textContent = s.total_score;
      $("end-route-cost").textContent = s.route_score;
      $("end-pac-penalty").textContent = "+" + s.pacman_penalty;
      $("end-visited").textContent = `${s.visited} / ${s.required}`;
      drawQuiz("post-quiz", s.quiz, htmlQuizAnswers.post, null, "post");
    } else if (s.phase === "post_review") {
      const before = s.pre?.score ?? 0,
        after = s.post?.score ?? 0,
        diff = after - before;
      $("before-score").textContent = before + "/10";
      $("after-score").textContent = after + "/10";
      $("knowledge-change").textContent = (diff >= 0 ? "+" : "") + diff;
      drawQuiz("post-feedback", s.quiz, s.post.answers, s.post.corrections);
    }
    topOfPage();
  }

  // Pacman preserves teammate's 10x10 movement rules.
  function startPacman(board) {
    $("pac-results").hidden = true;
    pacSending = false;
    pacResults = null;
    pac = { ...board, trash: new Set(board.trash), moves: 0 };
    // Visual split only: collected items behave identically.
    pac.recycle = new Set(
      [...pac.trash].sort((a, b) => a - b).filter((_, i) => i % 2 === 0),
    );
    renderPacman();
  }
  function legal(pos, dir) {
    const n = pac.grid,
      r = Math.floor(pos / n),
      c = pos % n,
      change = DELTA[dir];
    return (
      !!change &&
      r + change[0] >= 0 &&
      r + change[0] < n &&
      c + change[1] >= 0 &&
      c + change[1] < n
    );
  }
  function pacWon() {
    return pac.pos === pac.grid * pac.grid - 1 && pac.trash.size === 0;
  }
  function movePacman(dir) {
    if (!pac || pacSending || pacResults || pacWon() || !legal(pac.pos, dir))
      return;
    const [dr, dc] = DELTA[dir],
      r = Math.floor(pac.pos / pac.grid) + dr,
      c = (pac.pos % pac.grid) + dc;
    pac.pos = r * pac.grid + c;
    pac.trash.delete(pac.pos);
    pac.moves++;
    renderPacman();
    if (pacWon()) finishPacman();
  }
  function renderPacman() {
    if (!pac) return;
    const grid = $("pac-grid");
    grid.style.gridTemplateColumns = `repeat(${pac.grid},1fr)`;
    grid.replaceChildren();
    for (let r = pac.grid - 1; r >= 0; r--)
      for (let c = 0; c < pac.grid; c++) {
        const id = r * pac.grid + c,
          cell = document.createElement("div");
        cell.className =
          "pac-cell" + (id === pac.grid * pac.grid - 1 ? " exit" : "");
        if (id === pac.pos) {
          // PLAYER CHARACTER
          const img = document.createElement("img");
          img.src = "/assets/ust-pacman.png";
          img.alt = "Pacman";
          img.className = "pac-player-icon";

          cell.appendChild(img);
        } else if (pac.trash.has(id)) {
          // RECYCLING OR COMPOST ITEMS
          const img = document.createElement("img");

          if (pac.recycle.has(id)) {
            // RECYCLABLE WATER BOTTLE
            img.src = "/assets/water-bottle.png";
            img.alt = "Recyclable water bottle";
          } else {
            // COMPOSTABLE FOOD CONTAINER
            img.src = "/assets/clamshells.AVIF";
            img.alt = "Compostable food container";
          }
          img.className = "pac-item-icon";
          cell.appendChild(img);
        } else if (id === pac.grid * pac.grid - 1) {
          // EXIT
          cell.textContent = "🚪";
        }
        grid.append(cell);
      }
    $("pac-status").textContent =
      `Moves: ${pac.moves}   •   Items left: ${pac.trash.size}`;
    document
      .querySelectorAll("#pad button")
      .forEach(
        (b) => (b.disabled = pacWon() || !legal(pac.pos, b.dataset.dir)),
      );
  }
  async function finishPacman() {
    if (!pac || pacSending) return;
    pacSending = true;
    $("pac-status").textContent = "Challenge complete! Saving results...";
    try {
      pacResults = await api("/api/pacman/finish", {
        moves: pac.moves,
        turn: pac.turn,
      });
      $("pac-status").textContent = "All items collected!";
      const res = pacResults.round;
      $("pac-summary").textContent =
        `Your moves: ${res.moves} · Optimal: ${res.optimal_cost} · Penalty: +${res.penalty}`;
      $("pac-results").hidden = false;
    } catch (err) {
      notice(err.message);
      pacSending = false;
    }
  }

  $("submit-pre").addEventListener("click", () =>
    act("/api/pre-quiz", { answers: htmlQuizAnswers.pre }),
  );
  $("to-briefing").addEventListener("click", () => act("/api/continue", {}));
  $("launch-game").addEventListener("click", () => act("/api/continue", {}));
  $("to-pacman").addEventListener("click", () => act("/api/continue", {}));
  $("submit-post").addEventListener("click", () =>
    act("/api/post-quiz", { answers: htmlQuizAnswers.post }),
  );
  $("continue-route").addEventListener("click", () => {
    if (pacResults) {
      pac = null;
      render(pacResults.state);
    }
  });
  $("play-again").addEventListener("click", async () => {
    if (!confirm("Start another route with fresh edges and costs?")) return;
    htmlQuizAnswers.post = {};
    await act("/api/play-again", {});
  });
  $("help").addEventListener("click", () => $("context-dialog").showModal());
  for (const id of ["close-help", "ack-help"])
    $(id).addEventListener("click", () => $("context-dialog").close());
  document
    .querySelectorAll("#pad button")
    .forEach((b) =>
      b.addEventListener("click", () => movePacman(b.dataset.dir)),
    );
  document.addEventListener("keydown", (e) => {
    if ($("pacman").hidden || !pac || e.target instanceof HTMLInputElement)
      return;
    const dir = KEYS[e.key] || KEYS[e.key.toLowerCase()];
    if (dir) {
      e.preventDefault();
      movePacman(dir);
    }
  });

  function displaySimulationResults(job) {
    const body = $("simulation-summary");
    body.replaceChildren();
    for (const [strategy, summary] of Object.entries(job.summaries)) {
      const scores = summary.successful_total_score;
      const cells = [
        strategy === "random" ? "Random legal move" : "Expectimax",
        String(summary.runs),
        `${(summary.success_rate * 100).toFixed(1)}% (${Math.round(summary.success_rate * summary.runs)})`,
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
          `Trial ${seed.trial}: scenario=${seed.scenario_seed}, route/attack=${seed.route_seed}, ` +
          `board=${seed.board_seed}, policy=${seed.policy_seed}`,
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
    show("simulation");
    topOfPage();
  });
  $("back-to-game").addEventListener("click", () => {
    if (state) render(state);
  });
  $("run-simulation").addEventListener("click", startSimulation);

  api("/api/state")
    .then(render)
    .catch((err) => notice(err.message));
})();
