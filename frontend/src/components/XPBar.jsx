import React from 'react'
import { Box, Flex, HStack, Icon, Progress, Text } from '@chakra-ui/react'
import { Zap } from 'lucide-react'

const XP_PER_LEVEL = 100

export default function XPBar({
  xp = 0,
  level,
  xpForNext,
  xpForCurrent = 0,
  colorScheme = 'blue',
}) {
  const derivedLevel = level || Math.max(1, Math.floor(xp / XP_PER_LEVEL) + 1)
  const nextThreshold = xpForNext ?? derivedLevel * XP_PER_LEVEL
  const currentThreshold = xpForCurrent ?? (derivedLevel - 1) * XP_PER_LEVEL
  const span = Math.max(1, nextThreshold - currentThreshold)
  const progressed = Math.max(0, Math.min(xp - currentThreshold, span))
  const pct = Math.round((progressed / span) * 100)

  return (
    <Box w="100%">
      <Flex justify="space-between" align="center" mb={2}>
        <HStack spacing={1}>
          <Icon as={Zap} color="yellow.500" boxSize={4} />
          <Text fontSize="sm" fontWeight="medium" color="gray.700">
            Level {derivedLevel}
          </Text>
        </HStack>
        <Text fontSize="xs" color="gray.500">
          {xp} / {nextThreshold} XP
        </Text>
      </Flex>
      <Progress value={pct} colorScheme={colorScheme} size="sm" borderRadius="full" />
    </Box>
  )
}
