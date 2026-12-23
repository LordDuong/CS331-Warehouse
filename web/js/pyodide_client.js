// Connection between the page and the Pyodide worker.

// Raised when the user stops a computation.
export class CancelledError extends Error {
  constructor(message = "The Python task was stopped at your request.") {
    super(message);
    this.name = "CancelledError";
    this.cancelled = true;
  }
}

// Start the worker, call Python functions and restart it.
export class PyodideClient {
  constructor({ onProgress, onStatusChange } = {}) {
    this._onProgress = onProgress || (() => {});
    this._onStatusChange = onStatusChange || (() => {});
    this._worker = null;
    this._nextId = 1;
    this._pending = new Map();
    this._state = "idle";
    this._source = null;
    this._version = null;
    this._loadMs = null;
    this._readyPromise = null;
  }

  get isBusy() {
    return this._pending.size > 0;
  }

  get info() {
    return {
      state: this._state,
      source: this._source,
      version: this._version,
      loadMs: this._loadMs,
      busy: this.isBusy,
    };
  }

  _emitStatus(extra = {}) {
    this._onStatusChange({
      state: this._state,
      source: this._source,
      version: this._version,
      loadMs: this._loadMs,
      busy: this.isBusy,
      ...extra,
    });
  }

  start() {
    if (this._worker) {
      this._worker.terminate();
      this._worker = null;
    }
    this._state = "loading";
    this._source = null;
    this._loadMs = null;
    this._emitStatus();

    const worker = new Worker("js/worker.js", { type: "module" });
    this._worker = worker;

    this._readyPromise = new Promise((resolve, reject) => {
      worker.onmessage = (ev) => {
        const msg = ev.data || {};
        if (msg.type === "progress") {
          this._onProgress({ percent: msg.percent, message: msg.message });
          return;
        }
        if (msg.type === "ready") {
          this._state = "ready";
          this._source = msg.source;
          this._version = msg.version;
          this._loadMs = msg.loadMs;
          this._emitStatus();
          resolve({ source: msg.source, version: msg.version, loadMs: msg.loadMs });
          return;
        }
        if (msg.type === "fatal") {
          this._state = "error";
          this._emitStatus({ error: msg.error });
          reject(new Error(msg.error));
          return;
        }
        if (typeof msg.id !== "undefined") {
          const entry = this._pending.get(msg.id);
          if (!entry) {
            return;
          }
          this._pending.delete(msg.id);
          this._emitStatus();
          if (msg.ok) {
            entry.resolve(msg.result);
          } else {
            entry.reject(new Error(msg.error || "Unknown error."));
          }
        }
      };

      worker.onerror = (err) => {
        const message = err && err.message ? err.message : "Unknown Web Worker error.";
        this._state = "error";
        this._emitStatus({ error: message });
        for (const [, entry] of this._pending) {
          entry.reject(new Error(message));
        }
        this._pending.clear();
        reject(new Error(message));
      };
    });

    return this._readyPromise;
  }

  async call(fn, ...args) {
    if (!this._worker || !this._readyPromise) {
      throw new Error("The worker has not been started.");
    }
    await this._readyPromise;

    return new Promise((resolve, reject) => {
      const id = this._nextId++;
      this._pending.set(id, { resolve, reject });
      this._emitStatus();
      this._worker.postMessage({ id, fn, args });
    });
  }

  stopAndRestart() {
    if (this._worker) {
      this._worker.terminate();
      this._worker = null;
    }
    const cancelErr = new CancelledError();
    for (const [, entry] of this._pending) {
      entry.reject(cancelErr);
    }
    this._pending.clear();
    return this.start();
  }
}
