mergeInto(LibraryManager.library, {
  // Unity prévient la page (menu, score, consignes) : voir WebGLTemplates/Hockey/index.html
  HudSet: function (json) { if (window.hudSet) window.hudSet(JSON.parse(UTF8ToString(json))); },
});
