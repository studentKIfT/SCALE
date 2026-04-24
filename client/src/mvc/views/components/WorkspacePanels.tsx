export const WorkspacePanels = () => {
  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,0.8fr)]">
      <div className="rounded-3xl border border-white/70 bg-white/80 p-6 shadow-soft">
        <div className="flex items-center justify-between">
          <h3 className="text-xl">Blueprint canvas</h3>
          <button type="button" className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--teal-700)]">
            Open editor
          </button>
        </div>
        <div className="mt-6 rounded-2xl border border-dashed border-[var(--ink-700)]/30 bg-grid p-8">
          <div className="space-y-3 rounded-2xl bg-white/80 p-6">
            <p className="text-sm font-semibold text-[var(--ink-900)]">Flow draft</p>
            <p className="text-sm text-[var(--ink-700)]">
              Map customer actions, backstage processes, and system support layers. Drag cards to reorganize the flow.
            </p>
            <div className="mt-4 flex flex-wrap gap-2">
              {['Discovery', 'Onboarding', 'Activation', 'Retention'].map((stage) => (
                <span
                  key={stage}
                  className="rounded-full border border-[var(--teal-500)]/40 bg-[var(--teal-500)]/10 px-3 py-1 text-xs font-semibold text-[var(--teal-700)]"
                >
                  {stage}
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>

      <div className="rounded-3xl border border-white/70 bg-white/80 p-6 shadow-soft">
        <div className="flex items-center justify-between">
          <h3 className="text-xl">Assistant brief</h3>
          <button type="button" className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--teal-700)]">
            Ask update
          </button>
        </div>
        <div className="mt-6 space-y-4">
          {[
            {
              title: 'Key friction',
              detail: 'Users hesitate at onboarding due to unclear data usage. Add a short privacy explainer.',
            },
            {
              title: 'Opportunity',
              detail: 'Add a shared glossary for cross-team alignment before the workshop.',
            },
            {
              title: 'Next action',
              detail: 'Prepare a 5-slide snapshot of current milestones for Friday review.',
            },
          ].map((item) => (
            <div key={item.title} className="rounded-2xl border border-white/60 bg-white/70 p-4">
              <p className="text-sm font-semibold text-[var(--ink-900)]">{item.title}</p>
              <p className="mt-2 text-sm text-[var(--ink-700)]">{item.detail}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
