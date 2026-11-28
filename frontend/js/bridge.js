/**
 * PyWebView Python API Bridge wrapper
 */
class StudioBridge {
  static async call(method, ...args) {
    if (window.pywebview && window.pywebview.api && typeof window.pywebview.api[method] === 'function') {
      try {
        return await window.pywebview.api[method](...args);
      } catch (err) {
        console.error(`[Bridge Error] in ${method}:`, err);
        throw err;
      }
    } else {
      console.warn(`[Bridge Warn] PyWebView API not ready or method '${method}' not found.`);
      return null;
    }
  }

  static async ready() {
    if (window.pywebview && window.pywebview.api) {
      return true;
    }
    return new Promise((resolve) => {
      window.addEventListener('pywebviewready', () => {
        resolve(true);
      });
    });
  }
}
