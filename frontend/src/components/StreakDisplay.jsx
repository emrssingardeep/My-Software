import React from 'react'
import { HStack, Icon, Tag, Text } from '@chakra-ui/react'
import { Flame } from 'lucide-react'

export default function StreakDisplay({ days = 0, size = 'md' }) {
  const active = days > 0
  return (
    <Tag
      size={size}
      colorScheme={active ? 'orange' : 'gray'}
      borderRadius="full"
      px={3}
      py={1}
    >
      <HStack spacing={2}>
        <Icon as={Flame} color={active ? 'orange.500' : 'gray.400'} />
        <Text fontWeight="semibold">
          {days} day{days === 1 ? '' : 's'}
        </Text>
        <Text fontSize="xs" opacity={0.7}>
          streak
        </Text>
      </HStack>
    </Tag>
  )
}
