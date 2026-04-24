type WorkspaceHeroProps = {
  title: string;
  description: string;
};

export const WorkspaceHero = ({ title, description }: WorkspaceHeroProps) => {
  return (
    <div className="flex max-w-xl flex-col items-center gap-4 text-center">
      <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">{title}</h1>
      <p className="text-sm text-slate-500 dark:text-slate-400">{description}</p>
    </div>
  );
};
