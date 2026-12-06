/* Beararchy Theme for Zen */

:root {
  /* Core colors */
  --beararchy-background: {{ background }};
  --beararchy-surface: {{ lighter_background }};
  --beararchy-foreground: {{ foreground }};
  --beararchy-muted: {{ muted }};
  --beararchy-accent: {{ accent }};
  --beararchy-selection: {{ selection_background }};
  --beararchy-selection-foreground: {{ selection_foreground }};

  /* Zen's own accent hook, where Zen's chrome consults it */
  --zen-primary-color: {{ accent }};
}

/* Toolbars and window chrome */
#navigator-toolbox,
#nav-bar,
#TabsToolbar,
#PersonalToolbar {
  background-color: var(--beararchy-background) !important;
  color: var(--beararchy-foreground) !important;
}

/* The tab strip */
.tabbrowser-tab .tab-background {
  background-color: transparent !important;
}
.tabbrowser-tab .tab-label {
  color: var(--beararchy-muted) !important;
}
.tabbrowser-tab[selected] .tab-background {
  background-color: var(--beararchy-surface) !important;
}
.tabbrowser-tab[selected] .tab-label {
  color: var(--beararchy-foreground) !important;
}

/* URL and search bars */
#urlbar,
#searchbar {
  background-color: var(--beararchy-surface) !important;
  color: var(--beararchy-foreground) !important;
}
#urlbar[focused] {
  border-color: var(--beararchy-accent) !important;
}
#urlbar-input-container,
.urlbarView {
  background-color: var(--beararchy-surface) !important;
  color: var(--beararchy-foreground) !important;
}
.urlbarView-url {
  color: var(--beararchy-accent) !important;
}

/* Toolbar buttons */
.toolbarbutton-1:hover,
.toolbarbutton-1:hover:active {
  background-color: var(--beararchy-surface) !important;
}

/* Sidebar and panel surfaces */
.panel-subview,
#sidebar-box,
#sidebar-header {
  background-color: var(--beararchy-background) !important;
  color: var(--beararchy-foreground) !important;
}
