import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { Flex, Spinner } from '@chakra-ui/react'

import { useAuth } from './lib/auth.jsx'
import ProtectedRoute from './components/ProtectedRoute.jsx'
import RoleRoute from './components/RoleRoute.jsx'
import Layout from './components/Layout.jsx'

import Login from './pages/Login.jsx'

// Student
import StudentDashboard from './pages/student/Dashboard.jsx'
import StudentExercises from './pages/student/Exercises.jsx'
import StudentExerciseDetail from './pages/student/ExerciseDetail.jsx'
import StudentSubmissionResult from './pages/student/SubmissionResult.jsx'
import StudentGrades from './pages/student/Grades.jsx'
import StudentBadges from './pages/student/Badges.jsx'

// Teacher
import TeacherDashboard from './pages/teacher/Dashboard.jsx'
import TeacherExercises from './pages/teacher/Exercises.jsx'
import TeacherExerciseForm from './pages/teacher/ExerciseForm.jsx'
import TeacherClassGrid from './pages/teacher/ClassGrid.jsx'
import TeacherBulkUpload from './pages/teacher/BulkUpload.jsx'
import TeacherSubmissionReview from './pages/teacher/SubmissionReview.jsx'

// Admin
import AdminDashboard from './pages/admin/Dashboard.jsx'
import AdminUsers from './pages/admin/Users.jsx'
import AdminUserForm from './pages/admin/UserForm.jsx'
import AdminSettings from './pages/admin/Settings.jsx'

function RoleHome() {
  const { user, bootstrapped } = useAuth()
  if (!bootstrapped) {
    return (
      <Flex minH="100vh" align="center" justify="center">
        <Spinner size="xl" color="blue.500" thickness="4px" />
      </Flex>
    )
  }
  if (!user) return <Navigate to="/login" replace />
  if (user.role === 'student') return <Navigate to="/student/dashboard" replace />
  if (user.role === 'teacher') return <Navigate to="/teacher/dashboard" replace />
  if (user.role === 'admin') return <Navigate to="/admin/dashboard" replace />
  return <Navigate to="/login" replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />

      {/* Student area */}
      <Route
        path="/student"
        element={
          <ProtectedRoute>
            <RoleRoute role="student">
              <Layout role="student" />
            </RoleRoute>
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="dashboard" replace />} />
        <Route path="dashboard" element={<StudentDashboard />} />
        <Route path="exercises" element={<StudentExercises />} />
        <Route path="exercise/:id" element={<StudentExerciseDetail />} />
        <Route path="submission/:id" element={<StudentSubmissionResult />} />
        <Route path="grades" element={<StudentGrades />} />
        <Route path="badges" element={<StudentBadges />} />
      </Route>

      {/* Teacher area */}
      <Route
        path="/teacher"
        element={
          <ProtectedRoute>
            <RoleRoute role="teacher">
              <Layout role="teacher" />
            </RoleRoute>
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="dashboard" replace />} />
        <Route path="dashboard" element={<TeacherDashboard />} />
        <Route path="exercises" element={<TeacherExercises />} />
        <Route path="exercise/new" element={<TeacherExerciseForm />} />
        <Route path="exercise/:id/edit" element={<TeacherExerciseForm />} />
        <Route path="submission/:id" element={<TeacherSubmissionReview />} />
        <Route path="grid" element={<TeacherClassGrid />} />
        <Route path="bulk-upload" element={<TeacherBulkUpload />} />
      </Route>

      {/* Admin area */}
      <Route
        path="/admin"
        element={
          <ProtectedRoute>
            <RoleRoute role="admin">
              <Layout role="admin" />
            </RoleRoute>
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="dashboard" replace />} />
        <Route path="dashboard" element={<AdminDashboard />} />
        <Route path="users" element={<AdminUsers />} />
        <Route path="users/new" element={<AdminUserForm />} />
        <Route path="users/:id/edit" element={<AdminUserForm />} />
        <Route path="settings" element={<AdminSettings />} />
      </Route>

      <Route path="/" element={<RoleHome />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
