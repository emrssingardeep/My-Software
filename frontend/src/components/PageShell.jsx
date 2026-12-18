import React from 'react'
import {
  Alert,
  AlertDescription,
  AlertIcon,
  AlertTitle,
  Box,
  Flex,
  Heading,
  HStack,
  Spinner,
  Text,
  VStack,
} from '@chakra-ui/react'
import HelpPanel from './HelpPanel.jsx'

export default function PageShell({ help, children }) {
  return (
    <Box p={{ base: 4, md: 6 }} minH="100%">
      {help ? <HelpPanel {...help} /> : null}
      <VStack align="stretch" spacing={6}>
        {children}
      </VStack>
    </Box>
  )
}

PageShell.Header = function Header({ title, subtitle, actions }) {
  return (
    <Flex justify="space-between" align="flex-start" gap={4} flexWrap="wrap">
      <Box>
        <Heading size="lg" color="gray.900">
          {title}
        </Heading>
        {subtitle ? (
          <Text fontSize="sm" color="gray.500" mt={1}>
            {subtitle}
          </Text>
        ) : null}
      </Box>
      {actions ? <HStack spacing={2}>{actions}</HStack> : null}
    </Flex>
  )
}

export function Loading({ label = 'Loading...' }) {
  return (
    <HStack spacing={3} py={6} color="gray.500">
      <Spinner size="sm" />
      <Text fontSize="sm">{label}</Text>
    </HStack>
  )
}

export function ErrorAlert({ error, title = 'Something went wrong' }) {
  if (!error) return null
  const msg =
    typeof error === 'string'
      ? error
      : error?.response?.data?.detail ||
        error?.response?.data?.message ||
        error?.message ||
        'Unknown error'
  return (
    <Alert status="error" rounded="md">
      <AlertIcon />
      <Box>
        <AlertTitle>{title}</AlertTitle>
        <AlertDescription fontSize="sm">{String(msg)}</AlertDescription>
      </Box>
    </Alert>
  )
}
