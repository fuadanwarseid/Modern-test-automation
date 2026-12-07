const paths = {
  close: "M6 6l12 12M18 6 6 18",
  inbox: "M3 13h5l2 3h4l2-3h5M3 13l3-8h12l3 8v6H3v-6Z",
};

export default function Icon({ name, className, strokeWidth = 2 }) {
  return (
    <svg aria-hidden="true" className={className} width="24" height="24" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round">
      <path d={paths[name]} />
    </svg>
  );
}
