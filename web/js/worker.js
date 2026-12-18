/* Module Web Worker chạy Pyodide 314.0.8 và cầu nối bridge.py (MS15 §4.3).
 *
 * Bản offline (nếu có): tải pyodide-core-314.0.8.tar.bz2 từ Pyodide release 314.0.8
 * (https://github.com/pyodide/pyodide/releases/tag/314.0.8) và giải nén sao cho tồn tại
 * web/vendor/pyodide/pyodide.mjs. Nếu không có bản offline, worker tự chuyển sang CDN cố định.
 */

const PYODIDE_VERSION = "314.0.8";
const CDN_INDEX_URL = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
const CDN_MODULE_URL = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

const ALLOWED_FUNCTIONS = [
  "demo_catalog",
  "check_instance",
  "plan",
  "compare_plan_algorithms",
  "compare_search",
  "random_search_case",
  "random_instance",
  "energy_path",
  "compare_energy_paths",
  "energy_layer",
];
const ALLOWED_SET = new Set(ALLOWED_FUNCTIONS);

let pyodide = null;
let bridgeMod = null;
const bridgeFns = new Map();
let readyPromise = null;

function postProgress(percent, message) {
  self.postMessage({ type: "progress", percent, message });
}

async function initPyodide() {
  const t0 = performance.now();
  const localModuleUrl = new URL("../vendor/pyodide/pyodide.mjs", self.location.href).href;
  const localIndexUrl = new URL("../vendor/pyodide/", self.location.href).href;
  const bundleZipUrl = new URL("../bundle/py.zip", self.location.href).href;

  postProgress(10, "Đang kiểm tra bản Pyodide offline...");

  let source = "offline";
  let indexURL = localIndexUrl;
  let pyodideMod = null;
  try {
    pyodideMod = await import(localModuleUrl);
  } catch (_offlineErr) {
    source = "cdn";
    indexURL = CDN_INDEX_URL;
    postProgress(18, "Đang tải Pyodide 314.0.8 từ CDN jsDelivr...");
    pyodideMod = await import(CDN_MODULE_URL);
  }

  postProgress(38, "Đang khởi tạo CPython 3.14 (WebAssembly)...");
  pyodide = await pyodideMod.loadPyodide({ indexURL });

  postProgress(72, "Đang tải gói mã nguồn Python (bundle/py.zip)...");
  const resp = await fetch(bundleZipUrl, { cache: "no-store" });
  if (!resp.ok) {
    throw new Error(
      "Không tải được bundle/py.zip (HTTP " +
        resp.status +
        "). Hãy chạy: uv run python web/build.py"
    );
  }
  const buf = await resp.arrayBuffer();

  postProgress(88, "Đang giải nén và nạp module bridge...");
  pyodide.unpackArchive(buf, "zip", { extractDir: "/home/pyodide/app" });
  pyodide.runPython(
    "import importlib, sys\n" +
      "if '/home/pyodide/app' not in sys.path:\n" +
      "    sys.path.insert(0, '/home/pyodide/app')\n" +
      "importlib.invalidate_caches()\n"
  );
  bridgeMod = pyodide.pyimport("bridge");
  bridgeFns.clear();
  for (const name of ALLOWED_FUNCTIONS) {
    const fnObj = bridgeMod[name];
    if (typeof fnObj === "function") {
      bridgeFns.set(name, fnObj);
    }
  }

  const loadMs = Math.round(performance.now() - t0);
  postProgress(100, "Sẵn sàng (" + (source === "offline" ? "bản offline" : "CDN") + ").");
  self.postMessage({
    type: "ready",
    source,
    version: PYODIDE_VERSION,
    loadMs,
  });
}

readyPromise = initPyodide().catch((err) => {
  self.postMessage({
    type: "fatal",
    error: err && err.message ? err.message : String(err),
  });
});

self.onmessage = async function onMessage(ev) {
  const msg = ev.data || {};
  const { id, fn, args } = msg;
  if (typeof id === "undefined") {
    return;
  }

  try {
    await readyPromise;
    if (!bridgeMod) {
      self.postMessage({
        id,
        ok: false,
        error: "Pyodide chưa sẵn sàng để thực thi lệnh Python.",
      });
      return;
    }

    if (typeof fn !== "string" || !ALLOWED_SET.has(fn)) {
      self.postMessage({
        id,
        ok: false,
        error: "Hàm bridge không nằm trong danh sách cho phép: " + String(fn),
      });
      return;
    }

    const pyFn = bridgeFns.get(fn);
    if (typeof pyFn !== "function") {
      self.postMessage({
        id,
        ok: false,
        error: "Không tìm thấy hàm bridge: " + fn,
      });
      return;
    }

    const callArgs = Array.isArray(args) ? args : [];
    const rawJson = pyFn(...callArgs);
    const parsed = JSON.parse(rawJson);

    if (!parsed || parsed.ok === false) {
      self.postMessage({
        id,
        ok: false,
        error: (parsed && parsed.error) || "Lỗi không xác định từ cầu nối Python.",
      });
      return;
    }

    self.postMessage({ id, ok: true, result: parsed });
  } catch (err) {
    self.postMessage({
      id,
      ok: false,
      error: err && err.message ? err.message : String(err),
    });
  }
};
