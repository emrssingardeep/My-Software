import React from 'react'
import { Box, Button, Code, Flex, Heading, Text, VStack } from '@chakra-ui/react'

export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props)
    this.state = { error: null, info: null }
  }

  static getDerivedStateFromError(error) {
    return { error }
  }

  componentDidCatch(error, info) {
    this.setState({ info })
    // eslint-disable-next-line no-console
    console.error('[ErrorBoundary]', error, info)
  }

  handleReset = () => {
    this.setState({ error: null, info: null })
  }

  render() {
    if (this.state.error) {
      const stack = this.state.info?.componentStack || ''
      const match = stack.match(/in\s+(\w+)/)
      const componentName = match ? match[1] : 'component'
      return (
        <Flex minH="100vh" align="center" justify="center" p={6} bg="gray.50">
          <Box
            maxW="xl"
            w="100%"
            bg="white"
            borderWidth="1px"
            borderColor="red.200"
            rounded="lg"
            shadow="md"
            p={6}
          >
            <VStack align="stretch" spacing={3}>
              <Heading size="md" color="red.700">
                Something went wrong
              </Heading>
              <Text fontSize="sm">
                Failed to render <Code>{componentName}</Code>.
              </Text>
              <Box
                as="pre"
                bg="gray.50"
                borderWidth="1px"
                borderColor="gray.200"
                rounded="md"
                p={3}
                fontSize="xs"
                color="red.700"
                maxH="48"
                overflow="auto"
                whiteSpace="pre-wrap"
              >
                {String(this.state.error?.message || this.state.error)}
              </Box>
              <Flex gap={2}>
                <Button variant="outline" onClick={this.handleReset}>
                  Try again
                </Button>
                <Button colorScheme="blue" onClick={() => (window.location.href = '/')}>
                  Go home
                </Button>
              </Flex>
            </VStack>
          </Box>
        </Flex>
      )
    }
    return this.props.children
  }
}
