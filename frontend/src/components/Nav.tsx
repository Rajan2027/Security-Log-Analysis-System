import { NavLink } from 'react-router-dom';

import { useAuth } from '../auth/AuthContext';

export default function Nav() {
  const { user } = useAuth();
  if (!user) return null;
  return (
    <nav className="main-nav" aria-label="Main">
      <NavLink to="/events">Events</NavLink>
      <NavLink to="/logs/uploads">Upload history</NavLink>
      {user.role !== 'viewer' && <NavLink to="/logs/upload">Upload log</NavLink>}
    </nav>
  );
}
