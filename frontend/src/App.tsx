import { useCallback, useEffect, useRef, useState } from "react";
import { api, NOT_LEGAL } from "./api";

type Tab = "dashboard" | "molecule" | "retro" | "screen" | "evidence" | "data" | "settings";
const TABS: [Tab, string][] = [["dashboard", "Dashboard"], ["molecule", "Molecule"], ["retro", "Retrosynthesis"],
  ["screen", "Screening"], ["evidence", "Evidence"], ["data", "Data"], ["settings", "Settings"]];

function Err({ e }: { e: string | null }) { return e ? <div className="warn"><pre>{e}</pre></div> : null; }

function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  window.setTimeout(() => {
    link.remove();
    URL.revokeObjectURL(url);
  }, 1000);
}

function printReport(path: string, setError: (message: string) => void, opts?: RequestInit & { json?: unknown }) {
  const popup = window.open("", "_blank");
  if (!popup) {
    setError("The print window was blocked. Allow pop-ups for this local app and try again.");
    return;
  }
  api<string>(path, opts).then((content) => {
    popup.document.open();
    popup.document.write(content);
    popup.document.close();
    popup.focus();
    popup.print();
  }).catch((e) => {
    popup.close();
    setError(e.message);
  });
}

export default function App() {
  const [tab, setTab] = useState<Tab>("dashboard");
  const [status, setStatus] = useState<any>(null);
  const [jobToOpen, setJobToOpen] = useState<number | null>(null);
  const [projectId, setProjectId] = useState("");
  const [smiles, setSmiles] = useState("CC(=O)Oc1ccccc1C(=O)O");
  const refresh = useCallback(() => api("/api/status").then(setStatus).catch(() => setStatus(null)), []);
  const openJob = (id: number, selectedProjectId: string) => {
    setJobToOpen(id); setProjectId(selectedProjectId); setTab("retro");
  };
  useEffect(() => { refresh(); }, [refresh]);
  return (<>
    <header><strong>Retrosynth</strong>
      <span className="tag">{status ? (status.local_only ? "LOCAL-ONLY" : "external allowed") : "API offline"}</span>
      <nav>{TABS.map(([k, l]) => <button key={k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>{l}</button>)}</nav>
    </header>
    <main>
      <div className="banner">{NOT_LEGAL} Route suggestions require expert validation.</div>
      {!status && <div className="warn">Cannot reach the local API. Start it with scripts/launch.sh.</div>}
      {tab === "dashboard" && <Dashboard status={status} refresh={refresh} />}
      {tab === "molecule" && <Molecule smiles={smiles} setSmiles={setSmiles} projectId={projectId}
        setProjectId={setProjectId} openJob={openJob} />}
      {tab === "retro" && <Retro smiles={smiles} setSmiles={setSmiles} status={status} projectId={projectId}
        setProjectId={setProjectId}
        openJobId={jobToOpen} onJobOpened={() => setJobToOpen(null)} />}
      {tab === "screen" && <Screen smiles={smiles} setSmiles={setSmiles} />}
      {tab === "evidence" && <Evidence status={status} />}
      {tab === "data" && <DataTab onChange={refresh} />}
      {tab === "settings" && <SettingsTab onChange={refresh} />}
    </main></>);
}

function Dashboard({ status, refresh }: { status: any; refresh: () => void }) {
  if (!status) return null;
  const r = status.retrosynthesis;
  return (<section><h2>Dashboard</h2>
    <button onClick={refresh}>Re-check</button>
    {status.warnings.map((w: string, i: number) => <div className="warn" key={i}>{w}</div>)}
    <table><tbody>
      <tr><th>Version</th><td>{status.version}</td></tr>
      <tr><th>Mode</th><td>{status.local_only ? "Local-only (no external requests)" : "External requests allowed"}</td></tr>
      <tr><th>Reference records</th><td>{status.reference_records}</td></tr>
      <tr><th>Retrosynthesis backend</th><td>{r.ready ? "files present (run a test search to confirm)" : "NOT ready"}; engine {r.engine_version ?? "not installed"}</td></tr>
      <tr><th>GPU</th><td>{status.hardware.gpu ?? "none detected"}</td></tr>
      <tr><th>Data folder</th><td>{status.data_home}</td></tr>
    </tbody></table></section>);
}

function Molecule({ smiles, setSmiles, projectId, setProjectId, openJob }: any) {
  const [res, setRes] = useState<any>(null); const [err, setErr] = useState<string | null>(null);
  const [saved, setSaved] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [projects, setProjects] = useState<any[]>([]);
  const [project, setProject] = useState<any>(null);
  const [newProjectName, setNewProjectName] = useState("");
  const [projectMessage, setProjectMessage] = useState("");
  const loadProjects = () => api("/api/projects").then(setProjects).catch((e) => setErr(e.message));
  const loadProject = (id: string) => {
    if (!id) { setProject(null); return; }
    api(`/api/projects/${id}`).then(setProject).catch((e) => setErr(e.message));
  };
  useEffect(() => { loadProjects(); }, []);
  useEffect(() => { loadProject(projectId); }, [projectId]);
  const run = (save: boolean) => { setErr(null); setSaved(null);
    api("/api/molecule/validate", { json: {
      smiles, name: name || null, save, project_id: save && projectId ? Number(projectId) : undefined,
    } }).then((r) => {
      setRes(r);
      if (r.compound_id) {
        setSaved(`Saved as compound #${r.compound_id}${project ? ` in ${project.name}` : ""}`);
        if (projectId) loadProject(projectId);
        loadProjects();
      }
    }).catch((e) => setErr(e.message)); };
  const upload = (f?: File) => { if (!f) return; const fd = new FormData(); fd.append("file", f);
    api("/api/molecule/import", { method: "POST", body: fd }).then((r) => setRes({ import: r })).catch((e) => setErr(e.message)); };
  const createProject = () => {
    setErr(null); setProjectMessage("");
    api("/api/projects", { json: { name: newProjectName } }).then((created) => {
      setNewProjectName("");
      setProjectMessage(`Created project “${created.name}”.`);
      setProjectId(String(created.id));
      loadProjects();
    }).catch((e) => setErr(e.message));
  };
  const exportProject = () => {
    if (!project) return;
    const blob = new Blob([JSON.stringify(project, null, 2)], { type: "application/json" });
    const safeName = project.name.replace(/[^A-Za-z0-9._-]+/g, "_").replace(/^_+|_+$/g, "") || `project-${project.id}`;
    downloadBlob(blob, `${safeName}.json`);
  };
  const importProject = (file?: File) => {
    if (!file) return;
    setErr(null); setProjectMessage("");
    const form = new FormData();
    form.append("file", file);
    api("/api/projects/import", { method: "POST", body: form }).then((result) => {
      setProjectId(String(result.id));
      setProjectMessage(
        `Imported ${result.imported_compounds} molecules to ${result.name}. ` +
        `${result.search_history_not_restored} saved search entries were not restored.`
      );
      loadProjects();
    }).catch((e) => setErr(e.message));
  };
  const deleteProject = () => {
    if (!project || !window.confirm(`Delete project “${project.name}”? Saved molecule records will be preserved and left unassigned.`)) return;
    setErr(null);
    api(`/api/projects/${project.id}`, { method: "DELETE" }).then((result) => {
      setProjectId(""); setProject(null);
      setProjectMessage(`Project deleted. ${result.preserved_compounds} molecule records and ${result.preserved_jobs} search records were preserved.`);
      loadProjects();
    }).catch((e) => setErr(e.message));
  };
  return (<section><h2>Molecule workspace</h2>
    <label>SMILES<textarea rows={2} value={smiles} onChange={(e) => setSmiles(e.target.value)} /></label>
    <label>Name (optional)<input value={name} onChange={(e) => setName(e.target.value)} /></label>
    <p><button onClick={() => run(false)}>Validate</button> <button onClick={() => run(true)}>Validate and save</button>{" "}
      <label>Import SDF/MOL/CSV/SMI <input type="file" accept=".sdf,.sd,.mol,.csv,.smi,.txt" onChange={(e) => upload(e.target.files?.[0])} /></label></p>
    <Err e={err} />{saved && <div className="banner">{saved}</div>}
    <section><h3>Projects</h3>
      <p><small>Projects organize saved molecule records. Deleting a project preserves its records.</small></p>
      <label>Create project<input value={newProjectName} maxLength={200} onChange={(e) => setNewProjectName(e.target.value)} /></label>
      <button onClick={createProject} disabled={!newProjectName.trim()}>Create project</button>
      <label>Import project JSON<input type="file" accept=".json,application/json"
        onChange={(e) => { const file = e.target.files?.[0]; e.target.value = ""; importProject(file); }} /></label>
      <p><small>Import restores saved molecule records only. Search history metadata is reported but searches are not recreated.</small></p>
      <label>Save to project      <select value={projectId} onChange={(e) => setProjectId(e.target.value)}>
        <option value="">No project (unassigned)</option>
        {projects.map((item) => <option key={item.id} value={item.id}>
          {item.name} ({item.compound_count} molecules, {item.job_count} searches)
        </option>)}
      </select></label>
      {projectMessage && <div className="banner">{projectMessage}</div>}
      {project && <><p><strong>{project.name}</strong> · {project.compounds.length} saved molecule records</p>
        <button onClick={exportProject} disabled={project.compounds.length === 0}>Export project JSON</button>{" "}
        <button onClick={deleteProject}>Delete project</button>
        {project.compounds.length > 0 && <table><thead><tr><th>Name</th><th>Formula</th><th>SMILES</th><th>Saved</th></tr></thead><tbody>
          {project.compounds.map((compound: any) => <tr key={compound.id}>
            <td>{compound.name ?? "—"}</td><td>{compound.formula ?? "—"}</td><td><code>{compound.smiles}</code></td><td>{compound.created_at}</td>
          </tr>)}
        </tbody></table>}
          {project.jobs.length > 0 && <><h4>Retrosynthesis search history</h4>
            <table><thead><tr><th>Target</th><th>Status</th><th>Started</th><th>Error</th><th></th></tr></thead><tbody>
              {project.jobs.map((item: any) => <tr key={item.id}>
                <td><code>{item.target}</code></td><td>{item.status}</td><td>{item.created_at}</td>
                <td>{item.error ?? "—"}</td>
                <td><button onClick={() => openJob(item.id, String(project.id))}>Open search</button></td>
              </tr>)}
            </tbody></table>
          </>}
      </>}
    </section>
    {res && !res.import && (res.valid ? <><div dangerouslySetInnerHTML={{ __html: res.svg ?? "" }} />
      <table><tbody>{[["Canonical SMILES", res.canonical_smiles], ["Formula", res.formula], ["Mol. weight", res.mol_weight], ["InChIKey", res.inchikey]]
        .map(([k, v]) => <tr key={k as string}><th>{k}</th><td>{String(v)}</td></tr>)}</tbody></table>
      {res.normalization_changes.length > 0 && <div className="banner">Normalization (shown, not applied):<ul>{res.normalization_changes.map((c: string) => <li key={c}>{c}</li>)}</ul></div>}</>
      : <div className="warn">Invalid structure: {res.error}</div>)}
    {res?.import && <table><thead><tr><th>#</th><th>Valid</th><th>Canonical SMILES / error</th><th>InChIKey</th></tr></thead><tbody>
      {res.import.records.map((r: any, i: number) => <tr key={i}><td>{i + 1}</td><td>{r.valid ? "yes" : "no"}</td><td>{r.canonical_smiles ?? r.error}</td><td>{r.inchikey}</td></tr>)}</tbody></table>}
  </section>);
}

function Tree({ node }: { node: any }) {
  if (!node) return null;
  return (<li>{node.type === "mol" ? <code>{node.smiles}</code> : <em>reaction {node.metadata?.classification ?? ""}</em>}
    {node.in_stock !== undefined && <span> {node.in_stock ? "(in stock)" : "(not in stock)"}</span>}
    {node.children?.length > 0 && <ul className="tree">{node.children.map((c: any, i: number) => <Tree key={i} node={c} />)}</ul>}</li>);
}

function Retro({ smiles, setSmiles, status, projectId, setProjectId, openJobId, onJobOpened }: any) {
  const [starterText, setStarterText] = useState("");
  const [projects, setProjects] = useState<any[]>([]);
  const [limits, setLimits] = useState({ iteration_limit: 100, time_limit: 120, max_transforms: 6 });
  const [job, setJob] = useState<any>(null); const [err, setErr] = useState<string | null>(null);
  const [routeScreen, setRouteScreen] = useState<any>(null);
  const [routeFilter, setRouteFilter] = useState("all");
  const [routeQuery, setRouteQuery] = useState("");
  const [starterImportMessage, setStarterImportMessage] = useState("");
  const [nameResolutionMessage, setNameResolutionMessage] = useState("");
  const [diag, setDiag] = useState<any>(null); const [log, setLog] = useState(""); const timer = useRef<number>();
  const starterSmiles = starterText.split(/\r?\n/).map((line) => line.trim()).filter(Boolean);
  const importStarterFile = (file: File) => {
    const form = new FormData();
    form.append("file", file);
    setErr(null);
    api("/api/molecule/import", { method: "POST", body: form }).then((result) => {
      const valid = result.records.filter((record: any) => record.valid && record.canonical_smiles);
      const room = Math.max(0, 250 - starterSmiles.length);
      const seen = new Set(starterSmiles);
      const added: string[] = [];
      for (const record of valid) {
        if (seen.has(record.canonical_smiles) || added.length >= room) continue;
        seen.add(record.canonical_smiles);
        added.push(record.canonical_smiles);
      }
      setStarterText([...starterSmiles, ...added].join("\n"));
      setStarterImportMessage(`Added ${added.length}; skipped ${result.records.length - added.length} invalid, duplicate, or over-limit entries.`);
    }).catch((e) => setErr(e.message));
  };
  const poll = (id: number) => { api(`/api/retro/jobs/${id}`).then((j) => { setJob(j);
      if (j.target) setSmiles(j.target);
      if (j.status === "running" || j.status === "queued") timer.current = window.setTimeout(() => poll(id), 2000);
      else api(`/api/retro/jobs/${id}/log`).then(setLog).catch(() => {}); }).catch((e) => setErr(e.message)); };
  useEffect(() => () => window.clearTimeout(timer.current), []);
  useEffect(() => { api("/api/projects").then(setProjects).catch((e) => setErr(e.message)); }, []);
  useEffect(() => {
    if (openJobId === null) return;
    setErr(null); setJob(null); setLog(""); setRouteScreen(null);
    poll(openJobId);
    onJobOpened();
  }, [openJobId]);
  const start = () => { setErr(null); setJob(null); setLog(""); setRouteScreen(null);
    const request: Record<string, unknown> = { smiles, ...limits };
    if (starterSmiles.length > 0) request.starter_smiles = starterSmiles;
    if (projectId) request.project_id = Number(projectId);
    api("/api/retro/jobs", { json: request })
      .then((r) => poll(r.job_id)).catch((e) => setErr(e.message)); };
  const resolveTargetName = () => {
    setErr(null);
    setNameResolutionMessage("");
    api("/api/molecule/resolve-name", { json: { name: smiles } })
      .then((result) => {
        setSmiles(result.smiles);
        setNameResolutionMessage(`${result.name} → ${result.smiles} (${result.formula})${result.warning ? ` Warning: ${result.warning}` : ""}`);
      })
      .catch((e) => setErr(e.message));
  };
  const cancel = () => job && api(`/api/retro/jobs/${job.id}/cancel`, { method: "POST" }).then(() => poll(job.id));
  const screenRoute = () => { setErr(null); setRouteScreen(null);
    api(`/api/retro/jobs/${job.id}/screen`).then((result) => { setRouteScreen(result); setRouteFilter("all"); })
      .catch((e) => setErr(e.message)); };
  const exportRoute = (format: "html" | "csv" | "json") => {
    api<unknown>(`/api/retro/jobs/${job.id}/report?format=${format}`).then((content) => {
      const type = format === "csv" ? "text/csv" : format === "json" ? "application/json" : "text/html";
      const body = format === "json" ? JSON.stringify(content, null, 2) : String(content);
      downloadBlob(new Blob([body], { type }), `retrosynthesis-report.${format}`);
    }).catch((e) => setErr(e.message));
  };
  const rows = job?.result?.rows ?? [];
  const visibleRouteCompounds = (routeScreen?.compounds ?? []).filter((c: any) =>
    (routeFilter === "all" || c.screen.status === routeFilter) &&
    (!routeQuery.trim() || `${c.canonical_smiles} ${c.formula}`.toLowerCase().includes(routeQuery.trim().toLowerCase())));
  return (<section><h2>Work backward from a chemical</h2>
    <div className="banner">Route scores are model-derived heuristics (neural policy + stock availability), not experimental confidence. Suggestions require expert validation. This tool does not optimize routes around chemical controls.</div>
    {status && !status.retrosynthesis.ready && <div className="warn">Backend not ready, so no routes can be produced: {status.retrosynthesis.messages.join(" ")}</div>}
    <ol><li><label>Chemical to analyze (SMILES or name)<input value={smiles} onChange={(e) => { setSmiles(e.target.value); setNameResolutionMessage(""); }} placeholder="e.g. ethanol or CCO" /></label>
      <button onClick={resolveTargetName}>Convert name to SMILES locally</button>
      <small>Uses OPSIN offline for supported systematic/IUPAC names. Some common names may not resolve; nothing is sent online.</small>
      {nameResolutionMessage && <p><small>{nameResolutionMessage}</small></p>}</li>
      <li><label>Optional: chemicals available to you (one SMILES per line)
        <textarea rows={5} value={starterText} onChange={(e) => setStarterText(e.target.value)}
          placeholder={"Leave blank to use the configured stock catalog"} />
      </label>
      <label>Or import available chemicals
        <input type="file" accept=".sdf,.sd,.mol,.csv,.smi,.txt"
          onChange={(e) => { const file = e.target.files?.[0]; if (file) importStarterFile(file); e.currentTarget.value = ""; }} />
      </label>
      {starterImportMessage && <small>{starterImportMessage}</small>}
      <small>{starterSmiles.length} of 250 available chemicals entered. If provided, this list is the only stock used for this search; if blank, the configured stock catalog is used.</small></li></ol>
    <label>Save search in project (optional)<select value={projectId} onChange={(e) => setProjectId(e.target.value)}>
      <option value="">Do not assign to a project</option>
      {projects.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
    </select></label>
    <p><button onClick={start} disabled={!smiles.trim() || starterSmiles.length > 250 || status?.retrosynthesis.ready === false}>Find precursor routes</button>{" "}
      <button onClick={cancel} disabled={!job || !["running", "queued"].includes(job.status)}>Cancel search</button></p>
    <details><summary>Search limits</summary>
      {(["iteration_limit", "time_limit", "max_transforms"] as const).map((k) => <label key={k} style={{ marginRight: "1rem" }}>{k}{" "}
        <input style={{ width: "6rem" }} type="number" value={limits[k]} onChange={(e) => setLimits({ ...limits, [k]: Number(e.target.value) })} /></label>)}
    </details>{" "}
    <button onClick={() => api("/api/diagnostics/retrosynthesis").then(setDiag).catch((e) => setErr(e.message))}>Run diagnostics</button>
    <Err e={err} />{diag && <pre>{JSON.stringify(diag, null, 2)}</pre>}
    {job && <p>Job #{job.id}: <span className="tag">{job.status}</span> {job.error}</p>}
    {job?.status === "running" && <p>Searching... (progress is not reported by the engine; see log when finished)</p>}
    {job?.status === "done" && rows.length === 0 && <p>The engine finished but returned no rows.</p>}
    {rows.map((r: any, i: number) => {
      const targetStockInfo = r.stock_info?.[r.target];
      const targetStocks = Array.isArray(targetStockInfo) ? targetStockInfo
        : typeof targetStockInfo === "string" ? [targetStockInfo] : [];
      return <div key={i}><p>{r.is_solved ? "Route found" : "No complete route found"}; routes: {r.number_of_routes}; model score: {r.top_score}; search time: {Math.round(r.search_time)}s</p>
        {!r.is_solved && targetStocks.length > 0 &&
          <p>The target is already present in stock ({targetStocks.join(", ")}); the engine returned no precursor route.</p>}
        {(r.trees ?? []).map((t: any, j: number) => <details key={j}><summary>{r.is_solved ? `Route ${j + 1}` : `Incomplete search tree ${j + 1}`}</summary><ul className="tree"><Tree node={t} /></ul></details>)}
      </div>;
    })}
    {job?.status === "done" && <><p><button onClick={screenRoute}>Screen compounds in results</button>{" "}
      <button onClick={() => exportRoute("html")}>Export results HTML</button>{" "}
      <button onClick={() => exportRoute("csv")}>Export results CSV</button>{" "}
      <button onClick={() => exportRoute("json")}>Export results JSON</button>{" "}
      <button onClick={() => printReport(`/api/retro/jobs/${job.id}/report?format=html`, setErr)}>Print / Save results PDF</button></p>
      <p><small>Use the browser print dialog and choose “Save as PDF”.</small></p></>}
    {routeScreen && <section><h3>Precursor and route-compound screening</h3>
      <div className="warn">Overall: {routeScreen.overall} This is not legal clearance; only compounds present in the engine trees were screened.</div>
      <label>Filter by status<select value={routeFilter} onChange={(e) => setRouteFilter(e.target.value)}>
        <option value="all">All statuses</option>
        <option value="listed">Listed</option>
        <option value="possible_match">Possible match</option>
        <option value="conflicting_records">Conflicting records</option>
        <option value="unknown">Unknown</option>
        <option value="no_exact_match">No exact match</option>
      </select></label>
      <label>Find a precursor or route chemical<input value={routeQuery} onChange={(e) => setRouteQuery(e.target.value)} placeholder="Search SMILES or formula" /></label>
      <p>Showing {visibleRouteCompounds.length} of {routeScreen.compounds.length} route compounds.</p>
      <table><thead><tr><th>SMILES</th><th>Formula</th><th>Screen status</th><th>Screen label</th><th>Route locations</th></tr></thead>
        <tbody>{visibleRouteCompounds.map((c: any, i: number) => <tr key={`${c.inchikey}-${i}`}>
          <td><code>{c.canonical_smiles}</code></td><td>{c.formula}</td>
          <td>{LABEL[c.screen.status] ?? c.screen.status}{c.screen.matches.some((m: any) => m.is_sample) ? " (SAMPLE TEST DATA)" : ""}</td>
          <td>{c.screen.label}</td><td>{c.locations.map((loc: any) => loc.route === null ? "target" : `route ${loc.route + 1} (${loc.path.join(".") || "root"})`).join(", ")}</td>
        </tr>)}
        {visibleRouteCompounds.length === 0 && <tr><td colSpan={5}>No route compounds match this status.</td></tr>}
        </tbody></table>
      <p><small>{routeScreen.omissions.join(" ")}</small></p>
    </section>}
    {job?.result && <details><summary>Raw engine output and configuration</summary><pre>{JSON.stringify({ config: job.config, rows }, null, 2)}</pre></details>}
    {log && <details><summary>Job log</summary><pre>{log}</pre></details>}
  </section>);
}

const LABEL: Record<string, string> = { listed: "LISTED", possible_match: "POSSIBLE MATCH", conflicting_records: "CONFLICTING", unknown: "UNKNOWN", no_exact_match: "NO EXACT MATCH" };
function Screen({ smiles, setSmiles }: any) {
  const [name, setName] = useState(""); const [cas, setCas] = useState("");
  const [res, setRes] = useState<any>(null); const [err, setErr] = useState<string | null>(null);
  const go = () => { setErr(null); api("/api/screen", { json: { smiles, name: name || null, cas: cas || null } }).then(setRes).catch((e) => setErr(e.message)); };
  const report = (fmt: "html" | "csv" | "json") => api<unknown>(`/api/report?format=${fmt}`, {
    json: [{ smiles, name: name || null, cas: cas || null }],
  }).then((content) => downloadBlob(new Blob([
      fmt === "json" ? JSON.stringify(content, null, 2) : String(content),
    ], { type: fmt === "csv" ? "text/csv" : fmt === "json" ? "application/json" : "text/html" }),
      `screening-report.${fmt}`)).catch((e) => setErr(e.message));
  return (<section><h2>Hazard and regulatory screening</h2>
    <label>SMILES<input value={smiles} onChange={(e) => setSmiles(e.target.value)} /></label>
    <label>Name (optional, name-only matches are never "listed")<input value={name} onChange={(e) => setName(e.target.value)} /></label>
    <label>CAS (optional)<input value={cas} onChange={(e) => setCas(e.target.value)} /></label>
    <p><button onClick={go}>Screen</button> <button onClick={() => report("html")}>Export HTML</button> <button onClick={() => report("csv")}>Export CSV</button>{" "}
      <button onClick={() => report("json")}>Export JSON</button>{" "}
      <button onClick={() => printReport("/api/report?format=html", setErr,
        { json: [{ smiles, name: name || null, cas: cas || null }] })}>Print / Save PDF</button></p>
    <Err e={err} />
    {res && <><div className="banner"><span className="tag">{LABEL[res.screen.status]}</span> {res.screen.label}</div>
      <div className="warn">Overall: {res.overall}</div>
      {res.screen.reasons.map((r: string) => <p key={r}>{r}</p>)}
      {res.screen.matches.length > 0 && <table><thead><tr><th>Match</th><th>Category</th><th>Classification</th><th>Source</th><th>Jurisdiction</th><th>Published / retrieved</th><th>Evidence</th><th>Dataset version</th></tr></thead><tbody>
        {res.screen.matches.map((m: any) => <tr key={m.record_id + m.kind}><td>{m.kind}{m.is_sample && " (SAMPLE DATA)"}</td><td>{m.category}</td><td>{m.classification}</td>
          <td><a href={m.source_url} target="_blank" rel="noopener noreferrer">{m.source}</a></td><td>{m.jurisdiction}</td><td>{m.publication_date ?? "?"} / {m.retrieval_date}</td><td>{m.evidence_quality}</td>
          <td title={m.dataset_sha256}>{m.dataset_label} ({m.dataset_sha256.slice(0, 12)}...)</td></tr>)}</tbody></table>}
      <p><button onClick={() => { const note = prompt("Reviewer note") ?? ""; api(`/api/screen/${res.screening_id}/review`, { method: "POST", body: new URLSearchParams({ note }) }).then(() => alert("Review recorded in audit log")); }}>Mark reviewed</button>{" "}
        <small>Review does not turn a flagged or unresolved result into clearance.</small></p></>}
  </section>);
}

function Evidence({ status }: any) {
  const [q, setQ] = useState(""); const [prev, setPrev] = useState<any>(null);
  const [items, setItems] = useState<any[]>([]); const [err, setErr] = useState<string | null>(null);
  const load = () => api("/api/evidence").then(setItems).catch(() => {});
  useEffect(() => { load(); }, []);
  const preview = () => { setErr(null); api("/api/evidence/preview", { json: { query: q } }).then(setPrev).catch((e) => setErr(e.message)); };
  const send = (refresh: boolean) => { setErr(null); api("/api/evidence/search", { json: { query: q, confirmed: true, refresh } }).then(() => { setPrev(null); load(); }).catch((e) => setErr(e.message)); };
  return (<section><h2>Live evidence lookup</h2>
    {status?.local_only && <div className="warn">Local-only mode is on: no external search will run. Change it in Settings.</div>}
    <label>Query<input value={q} onChange={(e) => setQ(e.target.value)} placeholder="e.g. compound name regulatory status" /></label>
    <p><button onClick={preview} disabled={q.length < 2}>Review what will be sent</button></p><Err e={err} />
    {prev && <div className="banner"><strong>This will leave your machine:</strong> {prev.sends}<p>
      <button onClick={() => send(false)}>Confirm and search</button> <button onClick={() => send(true)}>Confirm and refresh (skip cache)</button> <button onClick={() => setPrev(null)}>Cancel</button></p></div>}
    <p>Snippets are leads, not evidence. Open the source and confirm identity and status.</p>
    <table><thead><tr><th>Result</th><th>Domain</th><th>Official allowlist</th><th>Retrieved</th></tr></thead><tbody>
      {items.length === 0 && <tr><td colSpan={4}>No saved evidence.</td></tr>}
      {items.map((e, i) => <tr key={i}><td><a href={e.url} target="_blank" rel="noopener noreferrer">{e.title || e.url}</a><br /><small>{e.snippet}</small><br /><small>query: {e.query}</small></td>
        <td>{e.domain}</td><td>{e.official ? "yes" : "no"}</td><td>{e.retrieved_at}{e.stale && <span className="tag"> STALE</span>}</td></tr>)}</tbody></table></section>);
}

function DataTab({ onChange }: { onChange: () => void }) {
  const [snaps, setSnaps] = useState<any[]>([]); const [label, setLabel] = useState(""); const [sample, setSample] = useState(false);
  const [msg, setMsg] = useState<string | null>(null); const [err, setErr] = useState<string | null>(null);
  const [warnings, setWarnings] = useState<string[]>([]);
  const load = () => api("/api/reference/snapshots").then(setSnaps);
  useEffect(() => { load(); }, []);
  const upload = (f?: File) => { if (!f) return; setErr(null); setMsg(null); setWarnings([]);
    const fd = new FormData(); fd.append("file", f); fd.append("label", label || f.name); fd.append("is_sample", String(sample));
    api("/api/reference/import", { method: "POST", body: fd }).then((r) => {
      setMsg(`Imported ${r.accepted} records`); setWarnings(r.warnings ?? []); load(); onChange();
    }).catch((e) => setErr(e.message)); };
  const toggle = (s: any) => api(`/api/reference/snapshots/${s.id}/active?active=${!s.active}`, { method: "POST" }).then(() => { load(); onChange(); });
  return (<section><h2>Reference data</h2>
    <div className="banner">No regulatory data ships with this app. Import only official, citable sources with full provenance (see data/templates/). Imports are all-or-nothing.</div>
    <label>Label<input value={label} onChange={(e) => setLabel(e.target.value)} /></label>
    <label><input type="checkbox" style={{ width: "auto" }} checked={sample} onChange={(e) => setSample(e.target.checked)} /> This is sample/test data (not regulatory)</label>
    <p><input type="file" accept=".csv,.json" onChange={(e) => upload(e.target.files?.[0])} /></p>
    {msg && <div className="banner">{msg}{warnings.map((warning) =>
      <p key={warning}><strong>Import warning:</strong> {warning}</p>)}</div>}<Err e={err} />
    <table><thead><tr><th>#</th><th>Label</th><th>File</th><th>SHA-256</th><th>Records</th><th>Sample</th><th>Active</th></tr></thead><tbody>
      {snaps.length === 0 && <tr><td colSpan={7}>No reference data. Screening will report UNKNOWN.</td></tr>}
      {snaps.map((s) => <tr key={s.id}><td>{s.id}</td><td>{s.label}</td><td>{s.source_file}</td><td><small>{s.sha256.slice(0, 16)}...</small></td><td>{s.record_count}</td><td>{s.is_sample ? "SAMPLE" : "no"}</td>
        <td><button onClick={() => toggle(s)}>{s.active ? "Active - roll back" : "Inactive - restore"}</button></td></tr>)}</tbody></table></section>);
}

function SettingsTab({ onChange }: { onChange: () => void }) {
  const [s, setS] = useState<any>(null); const [audit, setAudit] = useState<any[]>([]);
  const [apiKey, setApiKey] = useState(""); const [keyMsg, setKeyMsg] = useState(""); const [keyErr, setKeyErr] = useState<string | null>(null);
  const load = () => { api("/api/settings").then(setS); api("/api/audit").then(setAudit); };
  useEffect(load, []);
  const set = (patch: any) => api("/api/settings", { json: patch }).then(() => { load(); onChange(); });
  const saveKey = () => api("/api/settings/api-key", { method: "POST", json: { api_key: apiKey } })
    .then(() => { setApiKey(""); setKeyMsg("Saved to the OS keyring."); setKeyErr(null); load(); })
    .catch((e) => { setKeyMsg(""); setKeyErr(e.message); });
  if (!s) return null;
  return (<section><h2>Settings and privacy</h2>
    <p><label><input type="checkbox" style={{ width: "auto" }} checked={s.local_only} onChange={(e) => set({ local_only: e.target.checked })} /> Local-only mode (no external requests)</label></p>
    <p><label><input type="checkbox" style={{ width: "auto" }} checked={s.external_search_enabled} onChange={(e) => set({ external_search_enabled: e.target.checked })} /> Enable external evidence search ({s.search_provider})</label></p>
    <p>Search API key: {s.api_key_configured ? "configured" : "not configured"}. Enter a key to store it in the OS keyring; the key is never returned or written to the audit log.</p>
    <label>Brave Search API key<input type="password" autoComplete="new-password" value={apiKey} onChange={(e) => setApiKey(e.target.value)} /></label>
    <button disabled={!apiKey} onClick={saveKey}>Save key to OS keyring</button>
    {keyMsg && <div className="banner">{keyMsg}</div>}<Err e={keyErr} />
    <p>If the OS keyring is unavailable, set <code>RETROSYNTH_SEARCH_API_KEY</code> in the app environment.</p>
    <p>Telemetry: none. Nothing is uploaded automatically.</p>
    <button onClick={() => api("/api/cache", { method: "DELETE" }).then(load)}>Clear search cache</button>
    <h3>Audit log</h3><table><tbody>{audit.map((a, i) => <tr key={i}><td>{a.at}</td><td>{a.action}</td><td><small>{JSON.stringify(a.detail)}</small></td></tr>)}</tbody></table></section>);
}
