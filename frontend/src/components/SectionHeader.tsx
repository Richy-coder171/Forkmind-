export function SectionHeader({ title, eyebrow }: { title: string; eyebrow?: string }) {
  return (
    <div className="mb-5">
      {eyebrow ? <p className="mb-1 text-xs uppercase tracking-[0.18em] text-sky">{eyebrow}</p> : null}
      <h2 className="text-2xl font-semibold tracking-normal text-white">{title}</h2>
    </div>
  );
}

