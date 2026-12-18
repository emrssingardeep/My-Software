import React from 'react'
import { Outlet, useNavigate } from 'react-router-dom'
import {
  Avatar,
  Box,
  Button,
  Flex,
  HStack,
  Icon,
  Text,
  useBreakpointValue,
} from '@chakra-ui/react'
import { LogOut } from 'lucide-react'
import Sidebar from './Sidebar.jsx'
import { useAuth } from '../lib/auth.jsx'

export default function Layout({ role }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const showLabel = useBreakpointValue({ base: false, sm: true })

  const handleLogout = async () => {
    await logout()
    navigate('/login', { replace: true })
  }

  return (
    <Flex minH="100vh" bg="gray.50">
      <Sidebar role={role} />
      <Flex direction="column" flex={1} minW={0}>
        <Flex
          as="header"
          h={16}
          bg="white"
          borderBottomWidth="1px"
          borderColor="gray.200"
          align="center"
          justify="space-between"
          px={{ base: 4, md: 6 }}
        >
          <Box minW={0}>
            <Text fontSize="xs" textTransform="uppercase" letterSpacing="wide" color="gray.400">
              {role}
            </Text>
          </Box>
          <HStack spacing={3}>
            {user ? (
              <HStack display={{ base: 'none', sm: 'flex' }} spacing={2}>
                <Avatar size="sm" name={user.full_name || user.username} />
                <Box>
                  <Text fontSize="sm" fontWeight="medium" color="gray.900">
                    {user.full_name || user.username}
                  </Text>
                  <Text fontSize="xs" color="gray.500">
                    @{user.username}
                  </Text>
                </Box>
              </HStack>
            ) : null}
            <Button
              size="sm"
              variant="outline"
              leftIcon={<Icon as={LogOut} boxSize={4} />}
              onClick={handleLogout}
            >
              {showLabel ? 'Sign out' : ''}
            </Button>
          </HStack>
        </Flex>
        <Box as="main" flex={1} minW={0}>
          <Outlet />
        </Box>
      </Flex>
    </Flex>
  )
}
