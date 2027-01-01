import Link from "next/link";

export default function Navbar() {
  return (
    <header className="site-header">
      <nav className="site-nav" aria-label="Main navigation">
        <Link href="/" className="brand" aria-label="Ghost Contracts home">
          <img src="/logo.svg" alt="" width="36" height="36" />
          <span>Ghost Contracts</span>
        </Link>
        <Link href="/workspace" className="nav-cta">
          Analyse a contract
        </Link>
      </nav>
    </header>
  );
}
