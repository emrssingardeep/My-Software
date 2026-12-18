import React, { useState } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import {
  Alert,
  AlertIcon,
  Box,
  Button,
  Container,
  Flex,
  FormControl,
  FormErrorMessage,
  FormLabel,
  Heading,
  HStack,
  Icon,
  Input,
  Text,
  VStack,
} from '@chakra-ui/react'
import { GraduationCap } from 'lucide-react'
import { useAuth } from '../lib/auth.jsx'

function roleHome(role) {
  if (role === 'student') return '/student/dashboard'
  if (role === 'teacher') return '/teacher/dashboard'
  if (role === 'admin') return '/admin/dashboard'
  return '/'
}

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [serverError, setServerError] = useState(null)

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm()

  const onSubmit = async (data) => {
    setServerError(null)
    try {
      const user = await login(data.username.trim(), data.password)
      const dest = location.state?.from?.pathname || roleHome(user.role)
      navigate(dest, { replace: true })
    } catch (err) {
      setServerError(err.message || 'Login failed')
    }
  }

  return (
    <Flex
      minH="100vh"
      align="center"
      justify="center"
      p={6}
      bgGradient="linear(to-br, blue.50, white, blue.100)"
    >
      <Container maxW="md">
        <VStack spacing={4}>
          <Flex
            h={14}
            w={14}
            rounded="xl"
            bg="blue.500"
            color="white"
            align="center"
            justify="center"
            shadow="md"
          >
            <Icon as={GraduationCap} boxSize={8} />
          </Flex>
          <Box textAlign="center">
            <Heading size="lg">English Lab</Heading>
            <Text fontSize="sm" color="gray.600">
              Sign in to your account
            </Text>
          </Box>

          <Box
            w="100%"
            bg="white"
            shadow="sm"
            borderWidth="1px"
            borderColor="gray.200"
            rounded="xl"
            p={6}
          >
            <form onSubmit={handleSubmit(onSubmit)} noValidate>
              <VStack spacing={4} align="stretch">
                <FormControl isInvalid={!!errors.username}>
                  <FormLabel htmlFor="username">Username</FormLabel>
                  <Input
                    id="username"
                    type="text"
                    autoComplete="username"
                    autoFocus
                    {...register('username', { required: 'Username is required' })}
                  />
                  <FormErrorMessage>{errors.username?.message}</FormErrorMessage>
                </FormControl>

                <FormControl isInvalid={!!errors.password}>
                  <FormLabel htmlFor="password">Password</FormLabel>
                  <Input
                    id="password"
                    type="password"
                    autoComplete="current-password"
                    {...register('password', { required: 'Password is required' })}
                  />
                  <FormErrorMessage>{errors.password?.message}</FormErrorMessage>
                </FormControl>

                {serverError ? (
                  <Alert status="error" rounded="md">
                    <AlertIcon />
                    <Text fontSize="sm">{serverError}</Text>
                  </Alert>
                ) : null}

                <Button
                  type="submit"
                  colorScheme="blue"
                  isLoading={isSubmitting}
                  loadingText="Signing in"
                  w="100%"
                >
                  Sign in
                </Button>
              </VStack>
            </form>
          </Box>

          <Text fontSize="xs" color="gray.500" textAlign="center">
            Self-hosted school English-learning platform
          </Text>
        </VStack>
      </Container>
    </Flex>
  )
}
