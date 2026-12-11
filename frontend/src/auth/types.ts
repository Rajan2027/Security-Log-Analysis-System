export type Role = 'admin' | 'analyst' | 'viewer';

export interface ApiUser {
  id: number;
  username: string;
  email: string;
  role: Role;
}

export const ROLE_LABELS: Record<Role, string> = {
  admin: 'Admin',
  analyst: 'Analyst',
  viewer: 'Viewer',
};
