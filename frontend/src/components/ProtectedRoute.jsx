import React from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { Flex, Spinner } from '@chakra-ui/react'
import { useAuth } from '../lib/auth.jsx'

export default function ProtectedRoute({ children }) {
  const { isAuthenticated, bootstrapped } = useAuth()
  const location = useLocation()

  if (!bootstrapped) {
    return (
      <Flex minH="100vh" align="center" justify="center">
        <Spinner size="xl" color="blue.500" thickness="4px" />
      </Flex>
    )
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  return children
}
