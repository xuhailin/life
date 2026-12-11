import { createLocalModels } from './local-models.js';

export function setupStorageTools(storage, camera, frameModel) {
  const tools = document.querySelector('#storage-tools');
  const files = document.querySelector('#model-files');
  const add = document.querySelector('#import-model');
  const notice = document.querySelector('#model-notice');
  const markets = document.querySelector('#markets');
  const nav = tools.querySelector('.model-nav');
  const name = document.querySelector('#model-name');
  const previous = document.querySelector('#previous-model');
  const next = document.querySelector('#next-model');
  const local = createLocalModels(storage);
  let index = -1;
  let pending = true;
  let loadingNotice = '';

  function select(i, frame = true) {
    if (i < -1 || i >= storage.count) return;
    while (name.options.length <= storage.count) {
      const n = name.options.length - 1;
      name.add(new Option(storage.viewModel(n, camera.aspect, camera.fov).name, String(n)));
    }
    index = i;
    name.value = String(i);
    nav.hidden = storage.count === 0;
    previous.disabled = i === -1;
    next.disabled = i === storage.count - 1;
    if (frame && !tools.hidden) {
      frameModel(i === -1 ? { eye: storage.entry, look: storage.look } : storage.viewModel(i, camera.aspect, camera.fov));
    }
  }

  async function initialize() {
    const messages = [];
    try {
      const catalog = await storage.ready;
      if (catalog.failed.length) messages.push('未能载入：' + catalog.failed.join('、'));
    } catch {
      messages.push('暂时无法读取项目模型清单');
    }
    const restored = await local.restore();
    if (restored.failed.length) messages.push('未能恢复：' + restored.failed.join('、'));
    if (restored.unavailable) messages.push('浏览器存储不可用，模型仅在本次打开时可见');
    loadingNotice = messages.join('。');
    notice.textContent = loadingNotice;
    pending = add.disabled = false;
    select(-1, false);
  }
  notice.textContent = '正在打开模型…';
  initialize();

  async function importFiles(list) {
    if (pending || !list.length) return;
    add.disabled = pending = true;
    let latest;
    const errors = [];
    let added = 0, duplicates = 0, unsaved = 0;
    try {
      for (const file of list) {
        notice.textContent = '正在放入 ' + file.name;
        try {
          const result = await local.importFile(file);
          if (result.duplicate) duplicates++;
          else { latest = storage.count - 1; added++; }
          if (!result.saved) unsaved++;
        } catch (error) {
          errors.push(file.name + '：' + error.message);
        }
      }
      if (latest !== undefined) select(latest);
      const messages = [];
      if (added) messages.push('已放入 ' + added + ' 件模型');
      if (duplicates) messages.push(duplicates + ' 件已在本地收藏中');
      if (unsaved) messages.push('浏览器未能保存，部分模型仅本次可见');
      else if (added) messages.push('已保存在当前浏览器');
      notice.textContent = [...messages, ...errors].join('。');
    } finally {
      add.disabled = pending = false;
    }
  }

  name.addEventListener('change', () => select(Number(name.value)));
  previous.addEventListener('click', () => select(index - 1));
  next.addEventListener('click', () => select(index + 1));
  add.addEventListener('click', () => files.click());
  files.addEventListener('change', () => {
    const selected = Array.from(files.files);
    files.value = '';
    importFiles(selected);
  });
  window.addEventListener('dragover', event => {
    if (tools.hidden || !event.dataTransfer.types.includes('Files')) return;
    event.preventDefault();
    const canImport = !pending && !markets.open;
    event.dataTransfer.dropEffect = canImport ? 'copy' : 'none';
    tools.toggleAttribute('data-drop', canImport);
  });
  window.addEventListener('dragleave', event => {
    if (!event.relatedTarget) tools.removeAttribute('data-drop');
  });
  window.addEventListener('drop', event => {
    if (tools.hidden || !event.dataTransfer.types.includes('Files')) return;
    event.preventDefault();
    tools.removeAttribute('data-drop');
    if (!markets.open) importFiles(Array.from(event.dataTransfer.files));
  });
  return () => {
    tools.removeAttribute('data-drop');
    if (!pending) notice.textContent = loadingNotice;
    select(-1, false);
  };
}
