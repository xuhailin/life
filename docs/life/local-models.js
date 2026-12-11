const invalidFile = '这个文件无法读取，请选择完整的 GLB 2.0 模型。';

// Check the same JSON chunk the GLTFLoader will consume before giving it a URL.
function checkSelfContained(bytes) {
  const view = new DataView(bytes);
  if (view.byteLength < 20 || view.getUint32(0, true) !== 0x46546c67 ||
      view.getUint32(4, true) !== 2 || view.getUint32(8, true) !== view.byteLength) {
    throw new Error(invalidFile);
  }
  let model;
  for (let offset = 12; offset < view.byteLength;) {
    if (offset + 8 > view.byteLength) throw new Error(invalidFile);
    const size = view.getUint32(offset, true);
    const type = view.getUint32(offset + 4, true);
    const end = offset + 8 + size;
    if (end > view.byteLength || size % 4 !== 0) throw new Error(invalidFile);
    if (type === 0x4e4f534a) {
      if (offset !== 12) throw new Error(invalidFile);
      try {
        model = JSON.parse(new TextDecoder().decode(new Uint8Array(bytes, offset + 8, size)));
      } catch {
        throw new Error(invalidFile);
      }
    }
    offset = end;
  }
  if (model?.asset?.version !== '2.0') throw new Error(invalidFile);
  for (const key of ['buffers', 'images']) {
    const resources = model[key] ?? [];
    if (!Array.isArray(resources)) throw new Error(invalidFile);
    for (const [index, resource] of resources.entries()) {
      if (!resource || typeof resource !== 'object') throw new Error(invalidFile);
      if (resource.uri === undefined) {
        if (key === 'buffers' && index !== 0) throw new Error(invalidFile);
      } else if (typeof resource.uri !== 'string' || !/^data:[^,]*,/i.test(resource.uri)) {
        throw new Error('请导出内嵌贴图和缓冲数据的 GLB，这个文件引用了外部资源。');
      }
    }
  }
}

function withStore(mode, request) {
  return new Promise((resolve, reject) => {
    const open = indexedDB.open('life-storage-models', 1);
    open.onupgradeneeded = () => open.result.createObjectStore('models', { keyPath: 'id' });
    open.onerror = () => reject(open.error);
    open.onsuccess = () => {
      const db = open.result;
      try {
        const transaction = db.transaction('models', mode);
        const operation = request(transaction.objectStore('models'));
        transaction.oncomplete = () => resolve(operation.result);
        transaction.onabort = () => reject(transaction.error);
      } catch (error) {
        reject(error);
      } finally {
        // Pending transactions finish before IndexedDB closes the connection.
        db.close();
      }
    };
  });
}

export function createLocalModels(storage) {
  const placed = new Map();
  let pending = Promise.resolve();

  // File picker, drop and startup restoration share the same placement order.
  function queue(action) {
    const next = pending.then(action);
    pending = next.catch(() => {});
    return next;
  }

  async function place(file, name, savedId) {
    if (!(file instanceof Blob)) throw new Error(invalidFile);
    const bytes = await file.arrayBuffer();
    checkSelfContained(bytes);
    let id = savedId;
    if (!id) {
      if (!globalThis.crypto?.subtle) {
        throw new Error('请用 HTTPS 或 localhost 打开书房，再导入本地模型。');
      }
      const digest = await crypto.subtle.digest('SHA-256', bytes);
      id = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, '0')).join('');
    }
    const previous = placed.get(id);
    if (!previous) {
      const url = URL.createObjectURL(file);
      try {
        await storage.addModel({ name, url });
      } catch {
        throw new Error('模型未能摆放，请检查文件，或导出为普通 GLB 2.0 后重试。');
      } finally {
        URL.revokeObjectURL(url);
      }
    }
    const item = previous ?? { name, saved: false };
    placed.set(id, item);
    if (savedId) {
      item.saved = true;
    } else if (!item.saved) {
      try {
        await withStore('readwrite', store => store.put({ id, name: item.name, file, added: Date.now() }));
        item.saved = true;
      } catch {
        // The browser may still display the model when local storage is unavailable or full.
      }
    }
    return { ...item, duplicate: Boolean(previous) };
  }

  function importFile(file) {
    return queue(() => place(file, file?.name?.replace(/\.glb$/i, '').trim() || '本地模型'));
  }

  function restore() {
    return queue(async () => {
      let records;
      try {
        records = await withStore('readonly', store => store.getAll());
      } catch {
        return { loaded: 0, failed: [], unavailable: true };
      }
      records.sort((a, b) => a.added - b.added);
      let loaded = 0;
      const failed = [];
      for (const { id, name, file } of records) {
        try {
          const item = await place(file, name, id);
          if (!item.duplicate) loaded++;
        } catch {
          failed.push(name || '本地模型');
        }
      }
      return { loaded, failed, unavailable: false };
    });
  }

  return { restore, importFile };
}
