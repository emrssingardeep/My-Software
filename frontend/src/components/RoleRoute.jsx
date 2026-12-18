import React from 'react'
import { Navigate } from 'react-router-dom'
import { useAuth } from '../lib/auth.jsx'

export default function RoleRoute({ role, children }) {
  const { user } = useAuth()
  if (!user) {
    return <Navigate to="/login" replace />
  }
  if (user.role !== role) {
    const target =
      user.role === 'student'
        ? '/student/dashboard'
        : user.role === 'teacher'
        ? '/teacher/dashboard'
        : user.role === 'admin'
        ? '/admin/dashboard'
        : '/login'
    return <Navigate to={target} replace />
  }
  return children
}
